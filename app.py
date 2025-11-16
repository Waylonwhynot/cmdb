# import json
#
# from cmdb.types import get_instance
#
# # 模拟字段保存的json字符串
# jsonstr = """
# {
#     "type": "cmdb.types.IP",
#     "option": {
#         "prefix": "192"
#     },
#     "value": "168.168.1.1"
# }
# """
#
# obj = json.loads(jsonstr)
# print(obj)
#
#
#
# data_type = get_instance(obj.get('type'), **obj.get('option'))
# print(data_type.stringify(obj.get('value')))

from cmdb.models import drop_all, create_all

drop_all()
create_all()