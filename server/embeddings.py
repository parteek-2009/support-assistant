import logging

from psutil import Process

MODEL = "BAAI/bge-small-en-v1.5"
logger = logging.getLogger("vesper")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())


def load_model():
    process = Process()
    logger.info("before loading %s: %.1f MiB", MODEL, process.memory_info().rss / 2**20)
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL, threads=1)
    dimensions = len(next(model.embed(["startup"])))
    if dimensions != 384:
        raise RuntimeError("Unexpected embedding size")
    logger.info("after loading %s: %d dimensions, %.1f MiB",
                MODEL, dimensions, process.memory_info().rss / 2**20)
    return model
