"""S3 Storage for Log Archiving."""
import boto3
from botocore.exceptions import ClientError
from typing import Optional, Dict, Any, List
from datetime import datetime
import json
import gzip
import structlog
from config import settings

logger = structlog.get_logger()


class S3Storage:
    """S3 storage for archiving logs and data."""
    
    def __init__(
        self,
        bucket_name: Optional[str] = None,
        region: Optional[str] = None,
        access_key_id: Optional[str] = None,
        secret_access_key: Optional[str] = None
    ):
        self.bucket_name = bucket_name or getattr(settings, 's3_bucket_name', None)
        self.region = region or getattr(settings, 'aws_region', 'us-east-1')
        self.access_key_id = access_key_id or getattr(settings, 'aws_access_key_id', None)
        self.secret_access_key = secret_access_key or getattr(settings, 'aws_secret_access_key', None)
        
        self.s3_client = None
        self.logger = logger.bind(component="s3_storage")
        
        if self.bucket_name and self.access_key_id and self.secret_access_key:
            try:
                self.s3_client = boto3.client(
                    's3',
                    region_name=self.region,
                    aws_access_key_id=self.access_key_id,
                    aws_secret_access_key=self.secret_access_key
                )
                self.logger.info("S3 storage initialized", bucket=self.bucket_name)
            except Exception as e:
                self.logger.warning("S3 initialization failed", error=str(e))
        else:
            self.logger.warning("S3 not configured, archiving disabled")
    
    def archive_logs(
        self,
        logs: List[Dict[str, Any]],
        prefix: str = "logs",
        compress: bool = True
    ) -> Optional[str]:
        """Archive logs to S3."""
        if not self.s3_client or not self.bucket_name:
            return None
        
        try:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            key = f"{prefix}/{timestamp}.json"
            
            if compress:
                key += ".gz"
                data = gzip.compress(json.dumps(logs).encode('utf-8'))
            else:
                data = json.dumps(logs).encode('utf-8')
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=data,
                ContentType='application/json' if not compress else 'application/gzip'
            )
            
            self.logger.info("Logs archived to S3", key=key, count=len(logs))
            return key
        except ClientError as e:
            self.logger.error("S3 upload failed", error=str(e))
            return None
    
    def archive_request(
        self,
        request_data: Dict[str, Any],
        response_data: Dict[str, Any],
        prefix: str = "requests"
    ) -> Optional[str]:
        """Archive a single request/response pair."""
        if not self.s3_client or not self.bucket_name:
            return None
        
        try:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            request_id = request_data.get('id', 'unknown')
            key = f"{prefix}/{timestamp}_{request_id}.json.gz"
            
            archive_data = {
                "request": request_data,
                "response": response_data,
                "archived_at": datetime.utcnow().isoformat()
            }
            
            data = gzip.compress(json.dumps(archive_data).encode('utf-8'))
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=data,
                ContentType='application/gzip'
            )
            
            self.logger.debug("Request archived to S3", key=key)
            return key
        except ClientError as e:
            self.logger.error("S3 archive failed", error=str(e))
            return None
    
    def archive_cost_data(
        self,
        cost_data: Dict[str, Any],
        prefix: str = "costs"
    ) -> Optional[str]:
        """Archive cost data."""
        if not self.s3_client or not self.bucket_name:
            return None
        
        try:
            date = datetime.utcnow().strftime("%Y-%m-%d")
            key = f"{prefix}/{date}.json.gz"
            
            data = gzip.compress(json.dumps(cost_data).encode('utf-8'))
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=data,
                ContentType='application/gzip'
            )
            
            self.logger.info("Cost data archived to S3", key=key)
            return key
        except ClientError as e:
            self.logger.error("S3 cost archive failed", error=str(e))
            return None
    
    def list_archives(
        self,
        prefix: str = "logs",
        max_keys: int = 100
    ) -> List[str]:
        """List archived files."""
        if not self.s3_client or not self.bucket_name:
            return []
        
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            keys = [obj['Key'] for obj in response.get('Contents', [])]
            return keys
        except ClientError as e:
            self.logger.error("S3 list failed", error=str(e))
            return []
    
    def download_archive(self, key: str) -> Optional[Dict[str, Any]]:
        """Download and decompress an archive."""
        if not self.s3_client or not self.bucket_name:
            return None
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            data = response['Body'].read()
            
            if key.endswith('.gz'):
                data = gzip.decompress(data)
            
            return json.loads(data.decode('utf-8'))
        except ClientError as e:
            self.logger.error("S3 download failed", error=str(e))
            return None


# Global instance
s3_storage = S3Storage()

