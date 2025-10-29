import json

# serializer
def schedule_producer_serializer(data):
    return json.dumps(data).encode('utf-8')