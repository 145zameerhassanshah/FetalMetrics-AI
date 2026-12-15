import logging
import time

from backend.database.sqlite import database


logger = logging.getLogger(__name__)


def recover_interrupted_analyses():

    timestamp = int(time.time())

    with database() as con:

        con.execute("BEGIN IMMEDIATE")

        result = con.execute(
            """
            UPDATE examination_images

            SET
                analysis_status = 'failed',
                analysis_message = 'Analysis interrupted. Please retry.',
                hc_mm = NULL,
                updated_at = MAX(updated_at + 1, ?)

            WHERE analysis_status = 'processing'
            """,
            (timestamp,),
        )

        recovered = result.rowcount

    if recovered:

        logger.warning(
            "Recovered %s interrupted ultrasound analyses.",
            recovered,
        )

    return recovered
