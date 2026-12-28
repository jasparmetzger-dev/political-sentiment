from pathlib import Path
import logging

class Settings():
    BASE_ENDPOINT = "https://search.dip.bundestag.de/api/v1"
    API_KEY = "R2BZaee.DjdCyihKZMf8AOjtScubP2EVydegzjmBIQ"
    ROOT_DIR = Path(__file__).parent
    DB_PATH = ROOT_DIR.parents[1] / "data" / "political_sentiment.db"
    LOGGER_LEVEL = "INFO"

    START_YEAR = 1976 # first protocols in the database
    STUDY_START = 1998 # first weekly polls, start of the analysis
    PARTIES = ["CDU/CSU", "SPD", "AfD", "FDP", "GRUENE", "LINKE"] # the protocols do not separate CDU and CSU


    def configure_logging(self):
        logging.basicConfig(
            level=self.LOGGER_LEVEL,
            # format="%(asctime)s %(levelname)s %(name)s: %(message)s"
            format="[%(levelname)s] %(name)s: %(message)s"
        )

settings = Settings()
