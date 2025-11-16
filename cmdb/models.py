from sqlalchemy import Column, Integer, BigInteger, String, Text, Boolean
from sqlalchemy import ForeignKey, UniqueConstraint, create_engine
from sqlalchemy import text
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from . import config

import json
from .types import get_instance

Base = declarative_base()


class Reference:
    def __init__(self, ref: dict):
        self.schema = ref['schema']  # 引用的schema
        self.field = ref['field']  # 引用的field
        self.on_delete = ref.get('on_delete', 'disable')  # cascade, set_null, disable
        self.on_update = ref.get('on_update', 'disable')  # cascade, disable


class FieldMeta:
    def __init__(self, metastr: str):
        meta = json.loads(metastr)

        if isinstance(meta['type'], str):
            self.instance = get_instance(meta['type'])
        else:
            option = meta['type'].get('option')
            if option:
                self.instance = get_instance(meta['type']['name'], **option)
            else:
                self.instance = get_instance(meta['type']['name'])
        self.unique = meta.get('unique', False)
        self.nullable = meta.get('nullable', True)
        self.default = meta.get('default')
        self.multi = meta.get('multi', False)

        # 引用是一个json对象
        ref = meta.get('reference')
        if ref:
            self.reference = Reference(ref)
        else:
            self.reference = None


# 逻辑表
class Schema(Base):
    __tablename__ = "schema"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(48), nullable=False, unique=True)  # ← 唯一约束
    desc = Column(String(128), nullable=True)
    deleted = Column(Boolean, nullable=False, server_default=text("False"))

    fields = relationship('Field')  # 一对多：一个模型有多个字段


class Field(Base):
    __tablename__ = 'field'
    __table_args_ = (UniqueConstraint('schema_id', 'name'),)  # 同一个模型内，字段名不能重复 → 但不同模型可以有同名字段（如 Server.cpu 和 VM.cpu）

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(48), nullable=False)
    schema_id = Column(Integer, ForeignKey('schema.id'), nullable=False)
    meta = Column(Text, nullable=False)  # JSON 字符串，存类型、校验规则等
    ref_id = Column(Integer, ForeignKey('field.id'),
                    nullable=True)  # 自引用！例如：server.ip_address 的 ref_id 指向 ip_pool.address 字段 → 实现“业务外键”
    deleted = Column(Boolean, nullable=False, server_default=text("False"))

    schema = relationship('Schema')  # → 多对一：每个字段属于一个模型
    ref = relationship('Field', uselist=False)  # 自关联 1 对 1：当前字段引用了哪个字段（ref_id 指向的目标）→ uselist=False 表示返回单个对象（不是列表）

    @property  # 增加一个属性将meta解析成对象，注意不要使用metadata这个名字
    def meta_data(self):
        return FieldMeta(self.meta)


# 逻辑表的记录表
class Entity(Base):
    __tablename__ = 'entity'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    key = Column(String(64), nullable=False, unique=True)  # 业务唯一标识（如主机名 "web-01"、资产编号 "A1001"），全局唯一
    schema_id = Column(Integer, ForeignKey('schema.id'), nullable=False)
    deleted = Column(Boolean, nullable=False, server_default=text("False"))

    schema = relationship('Schema')  # → 多对一：每个实体属于一个模型（如属于 "Server"）


class Value(Base):
    __tablename__ = "value"
    __table_args__ = (
        UniqueConstraint('entity_id', 'field_id', name='uq_entity_field'),)  # 一个实体在一个字段上只能有一个值（EAV 模型的核心约束！）

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    value = Column(Text, nullable=False)
    field_id = Column(Integer, ForeignKey('field.id'), nullable=False)
    entity_id = Column(BigInteger, ForeignKey('entity.id'), nullable=False)
    deleted = Column(Boolean, nullable=False, server_default=text("False"))

    entity = relationship('Entity')
    field = relationship('Field')


"""
模型定义链：
Schema ←(1:N)→ Field（通过 schema_id）
Field ←(self 1:1)→ Field（通过 ref_id，实现字段引用）
数据实例链：
Entity ←(1:N)→ Value（通过 entity_id）
Field ←(1:N)→ Value（通过 field_id）
"""
# 引擎
engine = create_engine(config.URL, echo=config.DATABASE_DEBUG)


# 创建表
def create_all():
    Base.metadata.create_all(engine)


# 删除表
def drop_all():
    Base.metadata.drop_all(engine)


Session = sessionmaker(bind=engine)
session = Session()
