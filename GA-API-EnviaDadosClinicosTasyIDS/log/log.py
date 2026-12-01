import logging
import time


def iniciar_logging(log_filename):
    logging.basicConfig(
        filename=log_filename,
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    console_handler.setFormatter(formatter)
    logging.getLogger("").addHandler(console_handler)


def finalizar_logging(log_filename, start_time):
    end_time = time.time()
    elapsed_time = end_time - start_time
    logging.info("Tempo total de execução: {:.2f} segundos".format(elapsed_time))

    with open(log_filename, "a", encoding="utf-8") as log_file:
        log_file.write(
            "\n-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------\n"
        )
