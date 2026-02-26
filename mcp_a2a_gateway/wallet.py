"""Wallet module for x402 payment signing."""

import logging
from abc import ABC, abstractmethod

from bankofai.x402.clients import X402Client
from bankofai.x402.mechanisms.tron import ExactPermitTronClientMechanism
from bankofai.x402.signers.client import TronClientSigner
from bankofai.x402.types import PaymentRequired as x402PaymentRequiredResponse

from x402_a2a.core.wallet import process_payment_required
from x402_a2a.types import PaymentPayload

from mcp_a2a_gateway import config

logger = logging.getLogger(__name__)


class Wallet(ABC):
    """Abstract wallet interface for signing x402 payment requirements."""

    @abstractmethod
    async def sign_payment(
        self, requirements: x402PaymentRequiredResponse
    ) -> PaymentPayload:
        raise NotImplementedError


class TronLocalWallet(Wallet):
    """
    Local Tron wallet that signs payments using a private key from env.

    Reads TRON_PRIVATE_KEY and TRON_NETWORK from config.
    """

    def __init__(self) -> None:
        private_key = config.TRON_PRIVATE_KEY
        if not private_key:
            raise ValueError("TRON_PRIVATE_KEY environment variable is not set.")

        network = config.TRON_NETWORK

        signer = TronClientSigner.from_private_key(private_key)
        mechanism = ExactPermitTronClientMechanism(signer)

        self._client = X402Client()
        self._client.register(network, mechanism)
        logger.info("TronLocalWallet initialized for network: %s", network)

    async def sign_payment(
        self, requirements: x402PaymentRequiredResponse
    ) -> PaymentPayload:
        return await process_payment_required(requirements, self._client)


def create_wallet() -> Wallet | None:
    """Factory: creates a wallet if TRON_PRIVATE_KEY is configured, else returns None."""
    if not config.TRON_PRIVATE_KEY:
        logger.info(
            "TRON_PRIVATE_KEY not set. x402 payment signing is disabled."
        )
        return None
    try:
        return TronLocalWallet()
    except Exception as e:
        logger.error("Failed to initialize wallet: %s", e)
        return None
