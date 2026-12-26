from pathlib import Path
from .config import settings


class LocalStorage:
    def __init__(self, directory):
        self.root = Path(directory).resolve()
        self.root.mkdir(parents=True,exist_ok=True)

    def path(self,key):
        path = (self.root/key).resolve()
        if not path.is_relative_to(self.root): raise ValueError('Invalid storage key')
        return path

    def put(self,key,data):
        path = self.path(key); path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)

    def get(self,key): return self.path(key).read_bytes()
    def delete(self,key): self.path(key).unlink(missing_ok=True)


class S3Storage:
    def __init__(self,bucket,region):
        import boto3
        from botocore.config import Config
        self.client = boto3.client('s3',region_name=region,config=Config(connect_timeout=5,read_timeout=20,retries={'mode':'standard','max_attempts':2}))
        self.bucket = bucket

    def put(self,key,data):
        self.client.put_object(Bucket=self.bucket,Key=key,Body=data,ServerSideEncryption='AES256')

    def get(self,key):
        response = self.client.get_object(Bucket=self.bucket,Key=key)
        with response['Body'] as body:
            return body.read()

    def delete(self,key): self.client.delete_object(Bucket=self.bucket,Key=key)


def storage():
    config = settings()
    return S3Storage(config.s3_bucket,config.aws_region) if config.storage_backend == 's3' else LocalStorage(config.storage_directory)
