import json

# serializer
def media_producer_serializer(data):
    return json.dumps(data).encode('utf-8')