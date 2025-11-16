import importlib
import ipaddress

classes_cache = {}  # 类缓存
instances_cache = {}  # 实例缓存


def get_class(type: str):
    # 使用缓存
    cls = classes_cache.get(type)
    if cls:
        return cls
    raise TypeError(f'Wrong Type {type}. Not subclass of BaseType.')


def get_instance(type: str, **option):
    key = ",".join(f"{k}={v}" for k, v in sorted(option.items()))  # 先排序避免顺序差异
    key = f"{type}|{key}"

    instance = instances_cache.get(key)
    if instance:
        return instance

    obj = get_class(type)(**option)  # 从这里导入选项
    instances_cache[key] = obj
    return obj


def inject_classes_cache():
    """
    自动找出当前模块中所有继承自 BaseType 的类（如 Int, IP），并把它们注册到 classes_cache 缓存中。 这样用户就可以通过字符串名称（如 "Int"）获取类，而不用手动维护映射表。
    :return:
    """
    mod = globals().get('__package__') # 获取当前包名，如 'cmdb.types'
    for k, v in globals().items():  # 遍历所有全局名称和对象
        if type(v) == type and issubclass(v, BaseType) and k != 'BaseType':
            classes_cache[k] = v # 如 'Int' → Int 类
            classes_cache[".".join((mod, k))] = v # 如 'cmdb.types.Int' → Int 类

class BaseType:
    """cmdb 类型基类"""

    def __init__(self, **option):
        self.__dict__['option'] = option

    def __getattr__(self, item):  # 这是魔术方法的意义，忘了就去查文档
        return self.option[item]

    def stringify(self, value):
        """将原始值转换为字符串表示"""
        raise NotImplementedError("Subclasses must implement stringify method.")

    def parse(self, value_str):
        """将字符串解析为原始值"""
        raise NotImplementedError("Subclasses must implement parse method.")


class Int(BaseType):
    def stringify(self, value):
        """转换，错误的数据不要给默认值，就抛异常让外部捕获"""
        val = int(value)
        min = self.min
        if min and val < min:
            raise ValueError("too small")
        max = self.max
        if max and val > max:
            raise ValueError("too big")
        return str(val)

    def parse(self, value):
        return value


class IP(BaseType):
    """实现IP数据检验和转换"""

    def stringify(self, value):
        """错误的数据不要给默认值，就抛异常让外部捕获"""
        val = ipaddress.ip_address(value)
        prefix = self.prefix
        if prefix and not str(val).startswith(prefix):
            raise ValueError(f'Must start with {prefix}')

        return str(val)

    def parse(self, value):
        return value


inject_classes_cache() # 函数调用放在模块最后