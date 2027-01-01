import logging

from psutil import Process

MODEL = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384
logger = logging.getLogger("vesper")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())


def load_model():
    process = Process()
    logger.info("before loading %s: %.1f MiB", MODEL, process.memory_info().rss / 2**20)
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL, threads=1)
    dimensions = len(next(model.embed(["startup"])))
    if dimensions != DIMENSIONS:
        raise RuntimeError("Unexpected embedding size")
    logger.info("after loading %s: %d dimensions, %.1f MiB",
                MODEL, dimensions, process.memory_info().rss / 2**20)
    return model


def query_vector(model, query):
    vector = list(map(float, next(model.query_embed([query]))))
    if len(vector) != DIMENSIONS or not any(vector):
        raise ValueError("Invalid query embedding")
    return vector
