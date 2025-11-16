import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)  # 单独设置
logger.propagate = False  # 阻止传送给父logger

handler = logging.FileHandler('./test.log')
handler.setLevel(logging.INFO)
formatter = logging.Formatter(fmt="%(asctime)s [%(name)s %(funcName)s] %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)