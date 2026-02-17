import re

from utils import setup_logger
from schemas import RawShipmentData
from prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from llm_client import LLMClient
from port_mapper import PortMapper


logger = setup_logger(__name__)


class LLMExtractor:

    def __init__(self, client: LLMClient, port_mapper: PortMapper):

        self.client = client
        self.port_mapper = port_mapper


    def extract(self, text: str) -> RawShipmentData:

        logger.info("Running heuristic extraction.")

        heuristic_data = self._heuristic_extract(text)

        missing_ports = not (
            heuristic_data.origin_port_name and heuristic_data.destination_port_name
        )

        if not missing_ports:
            logger.info("Heuristic extraction sufficient.")
            return heuristic_data

        logger.info("Calling LLM extraction...")

        prompt = USER_PROMPT_TEMPLATE.format(
            subject="",
            body=text
        )

        response = self.client.chat_completion(
            SYSTEM_PROMPT,
            prompt
        )

        if response:

            llm_data = RawShipmentData(**response)

            return self._merge_results(
                heuristic_data,
                llm_data
            )

        return heuristic_data


    def _merge_results(
        self,
        heuristic: RawShipmentData,
        llm: RawShipmentData
    ) -> RawShipmentData:

        return RawShipmentData(

            incoterm=heuristic.incoterm or llm.incoterm,

            origin_port_name=
                heuristic.origin_port_name or llm.origin_port_name,

            destination_port_name=
                heuristic.destination_port_name or llm.destination_port_name,

            cargo_weight_kg=
                heuristic.cargo_weight_kg or llm.cargo_weight_kg,

            cargo_cbm=
                heuristic.cargo_cbm or llm.cargo_cbm,

            is_dangerous=
                heuristic.is_dangerous
                if heuristic.is_dangerous is not None
                else llm.is_dangerous
        )


    def _heuristic_extract(self, text: str) -> RawShipmentData:

        incoterms = [
            "FOB", "CIF", "EXW", "DAP", "DDP",
            "FCA", "CFR", "CPT", "CIP", "DPU"
        ]

        found_incoterm = None

        for term in incoterms:

            if re.search(r'\b' + term + r'\b', text, re.IGNORECASE):

                found_incoterm = term

                break

        return RawShipmentData(

            incoterm=found_incoterm,

            origin_port_name=None,

            destination_port_name=None,

            cargo_weight_kg=None,

            cargo_cbm=None,

            is_dangerous=False
        )
