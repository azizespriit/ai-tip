"""Constants for the architecture slice."""

from __future__ import annotations

SLICE_NAME = "architecture"

DOCUMENT_CLASS_STRUCTURED = "structured"
DOCUMENT_CLASS_SEMI_STRUCTURED = "semi_structured"
DOCUMENT_CLASS_UNSTRUCTURED = "unstructured"

STATUS_UPLOADED = "uploaded"
STATUS_EXTRACTING = "extracting"
STATUS_ANALYZING = "analyzing"
STATUS_EMBEDDING = "embedding"
STATUS_COMPLETED = "completed"
STATUS_COMPLETED_PARTIAL = "completed_partial"
STATUS_FAILED = "failed"

STAGE_UPLOAD = "upload"
STAGE_EXTRACT_TEXT = "extract_text"
STAGE_CLASSIFY = "classify_document"
STAGE_EXTRACT_PROFILE = "extract_profile"
STAGE_CHUNK = "chunk_document"
STAGE_EMBED_UPSERT = "embed_upsert"
STAGE_FINALIZE = "finalize"

STATUS_TO_STAGE = {
	STATUS_UPLOADED: STAGE_UPLOAD,
	STATUS_EXTRACTING: STAGE_EXTRACT_TEXT,
	STATUS_ANALYZING: STAGE_EXTRACT_PROFILE,
	STATUS_EMBEDDING: STAGE_EMBED_UPSERT,
	STATUS_COMPLETED: STAGE_FINALIZE,
	STATUS_COMPLETED_PARTIAL: STAGE_FINALIZE,
	STATUS_FAILED: STAGE_FINALIZE,
}

STATUS_TO_PROGRESS = {
	STATUS_UPLOADED: 5,
	STATUS_EXTRACTING: 20,
	STATUS_ANALYZING: 45,
	STATUS_EMBEDDING: 75,
	STATUS_COMPLETED: 100,
	STATUS_COMPLETED_PARTIAL: 100,
	STATUS_FAILED: 100,
}

ALLOWED_ZONE_TYPES = {"dmz", "internal", "cloud", "iot", "scada", "other"}

CANONICAL_ASSET_TYPE_MAP = {
	"server": "server",
	"web server": "server",
	"firewall": "firewall",
	"waf": "WAF",
	"web application firewall": "WAF",
	"ddos-protection": "WAF",
	"ddos protection": "WAF",
	"anti-ddos": "WAF",
	"dos protection": "WAF",
	"next gen firewall": "firewall",
	"siem": "SIEM",
	"soc platform": "SIEM",
	"endpoint": "endpoint",
	"workstation": "endpoint",
	"laptop": "endpoint",
	"desktop": "endpoint",
	"edr": "endpoint",
	"web app": "web_app",
	"web application": "web_app",
	"api gateway": "api_gateway",
	"gateway": "api_gateway",
	"apigateway": "api_gateway",
	"database": "database",
	"db": "database",
	"cache": "cache",
	"in-memory cache": "cache",
	"redis": "cache",
	"memcached": "cache",
	"message queue": "message_queue",
	"mq": "message_queue",
	"event bus": "message_queue",
	"service bus": "message_queue",
	"kafka": "message_queue",
	"rabbitmq": "message_queue",
	"queue worker": "server",
	"queue-worker": "server",
	"worker": "server",
	"background worker": "server",
	"object storage": "object_storage",
	"blob storage": "object_storage",
	"bucket storage": "object_storage",
	"s3": "object_storage",
	"minio": "object_storage",
	"kubernetes": "container_platform",
	"k8s": "container_platform",
	"container orchestrator": "container_platform",
	"container platform": "container_platform",
	"vpn": "VPN",
	"active directory": "AD",
	"domain controller": "AD",
	"iam": "IAM",
	"idp": "IAM",
	"identity provider": "IAM",
	"identity-provider": "IAM",
	"sso": "IAM",
	"oauth provider": "IAM",
	"oidc provider": "IAM",
	"secrets manager": "IAM",
	"secrets-manager": "IAM",
	"secret manager": "IAM",
	"secrets management": "IAM",
	"secret store": "IAM",
	"key management service": "IAM",
	"key management": "IAM",
	"key vault": "IAM",
	"azure key vault": "IAM",
	"aws secrets manager": "IAM",
	"hashicorp vault": "IAM",
	"vault": "IAM",
	"ids": "IDS_IPS",
	"ips": "IDS_IPS",
	"ids/ips": "IDS_IPS",
	"cdn": "proxy",
	"content delivery network": "proxy",
	"dns": "server",
	"dns resolver": "server",
	"dns server": "server",
	"reverse proxy": "proxy",
	"ingress controller": "proxy",
	"ingress": "proxy",
	"cert manager": "server",
	"certificate manager": "server",
	"backup": "server",
	"backup service": "server",
	"edr": "endpoint",
	"alerting": "server",
	"alertmanager": "server",
	"ci/cd": "server",
	"ci cd": "server",
	"cicd": "server",
	"monitoring": "server",
	"observability": "server",
	"sftp": "server",
	"sftp server": "server",
	"b2b gateway": "api_gateway",
	"partner gateway": "api_gateway",
	"mtls proxy": "proxy",
	"event streaming": "message_queue",
	"event stream": "message_queue",
	"streaming platform": "message_queue",
	"proxy": "proxy",
	"load balancer": "LB",
	"lb": "LB",
	"bastion": "bastion",
	"jump host": "bastion",
	"jumpbox": "bastion",
	"mail gateway": "mail_gateway",
	"secure email gateway": "mail_gateway",
	"smtp gateway": "mail_gateway",
}

CANONICAL_SERVICE_MAP = {
	"https": {"service_name": "HTTPS", "protocol": "TCP", "port": 443},
	"ldap": {"service_name": "LDAP", "protocol": "TCP", "port": 389},
	"kerberos": {"service_name": "Kerberos", "protocol": "TCP", "port": 88},
	"postgresql": {"service_name": "PostgreSQL", "protocol": "TCP", "port": 5432},
	"dns": {"service_name": "DNS", "protocol": "UDP", "port": 53},
	"ssh": {"service_name": "SSH", "protocol": "TCP", "port": 22},
	"rdp": {"service_name": "RDP", "protocol": "TCP", "port": 3389},
	"smb": {"service_name": "SMB", "protocol": "TCP", "port": 445},
	"syslog": {"service_name": "Syslog", "protocol": "UDP", "port": 514},
	"openvpn": {"service_name": "VPN", "protocol": "UDP", "port": 1194},
}

EXTRACTION_RETRIES = 2
LLM_RETRIES = 5
EMBED_RETRIES = 3

LOCK_TTL_SECONDS = 900

MAX_JSON_REPAIR_ATTEMPTS = 1
