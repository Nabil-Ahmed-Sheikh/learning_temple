"""Seed the AWS Solutions Architect Associate (SAA-C03) course.

Idempotent: running it again updates existing content in place.
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from courses.models import Course, Lesson, Module, Topic
from quizzes.models import Choice, Question

# ---------------------------------------------------------------------------
# Curriculum: module -> topics -> lessons (markdown)
# ---------------------------------------------------------------------------

CURRICULUM = [
    {
        "title": "Cloud Fundamentals & IAM",
        "description": "How AWS is organized, and how identities and permissions work.",
        "topics": [
            {
                "title": "AWS Global Infrastructure & Well-Architected Framework",
                "description": "Regions, Availability Zones, edge locations, and the design pillars the exam expects you to know.",
                "lessons": [
                    {
                        "title": "Regions, Availability Zones and Edge Locations",
                        "minutes": 10,
                        "content": """
## The building blocks of AWS

AWS is physically organized into **Regions**, **Availability Zones (AZs)** and **edge locations**. Almost every architecture question on the SAA exam leans on these concepts.

- A **Region** is a geographic area (e.g. `us-east-1`, `eu-west-2`). Regions are fully isolated from each other.
- An **Availability Zone** is one or more discrete data centers with redundant power, networking and connectivity inside a Region. Every Region has at least 3 AZs.
- **Edge locations** are sites used by **CloudFront** (CDN), **Route 53** and **AWS Global Accelerator** to serve content close to users. There are far more edge locations than Regions.

### Why this matters for architecture

> **High availability** = surviving the loss of an AZ.
> **Disaster recovery** = surviving the loss of a Region.

Key rules of thumb the exam loves:

- Deploying across **multiple AZs** protects against data-center failure (e.g. RDS Multi-AZ, an Auto Scaling group spanning AZs behind a load balancer).
- Deploying across **multiple Regions** protects against regional failure and reduces latency for global users (e.g. Route 53 failover, S3 Cross-Region Replication, DynamoDB global tables).
- Some services are **global** (IAM, Route 53, CloudFront), some are **regional** (S3, DynamoDB, Lambda), and some are **zonal** (EC2 instances, EBS volumes).

### Latency vs. durability vs. cost

When a question says *"lowest latency for users worldwide"* think **CloudFront / Global Accelerator**. When it says *"must survive the failure of a data center"* think **Multi-AZ**. When it says *"must survive a regional outage"* think **multi-Region**.
""",
                    },
                    {
                        "title": "The Well-Architected Framework",
                        "minutes": 8,
                        "content": """
## Six pillars to rule them all

The **AWS Well-Architected Framework** defines six pillars. Exam questions rarely name the framework directly, but its trade-offs are behind almost every scenario.

| Pillar | One-line summary |
|--------|-----------------|
| Operational Excellence | Run and monitor systems; improve continuously |
| Security | Protect data, systems and assets |
| Reliability | Recover from failures; meet demand |
| Performance Efficiency | Use resources efficiently as needs change |
| Cost Optimization | Avoid unneeded costs |
| Sustainability | Minimize environmental impact |

### Design principles you must internalize

- **Design for failure.** Assume everything fails: use multiple AZs, health checks, automatic recovery.
- **Decouple components.** Use queues (SQS) and topics (SNS) so one component's failure doesn't cascade.
- **Implement elasticity.** Scale out (more instances) rather than up (bigger instances) where possible; let Auto Scaling match capacity to demand.
- **Security in every layer.** Least-privilege IAM, encryption at rest and in transit, private subnets for anything that doesn't need internet exposure.

### How the exam tests this

A typical question gives you a scenario plus a constraint — *"most cost-effective"*, *"highly available"*, *"least operational overhead"*. The constraint tells you which pillar wins:

- *Least operational overhead* → managed/serverless services (Lambda, Fargate, Aurora Serverless, S3).
- *Most cost-effective* → Spot, S3 lifecycle tiers, right-sizing, serverless pay-per-use.
- *Highly available* → Multi-AZ, load balancing, Auto Scaling, stateless tiers.
""",
                    },
                ],
            },
            {
                "title": "Identity & Access Management (IAM)",
                "description": "Users, groups, roles, and policies — the permission system that secures every AWS account.",
                "lessons": [
                    {
                        "title": "IAM Users, Groups, Roles and Policies",
                        "minutes": 12,
                        "content": """
## The four core IAM identities

- **Users** — long-term identities for people or applications, with passwords or access keys.
- **Groups** — collections of users; you attach policies to a group and every member inherits them. Groups cannot be nested and cannot be a principal in a policy.
- **Roles** — identities **assumed temporarily** by trusted entities (EC2 instances, Lambda functions, users from another account, federated users). Roles issue **temporary credentials** via STS — there is nothing to rotate or leak long-term.
- **Policies** — JSON documents that allow or deny actions on resources.

### The golden rules

1. **Never use the root account** for daily work. Lock it down with MFA and use it only for tasks that truly require it.
2. **Prefer roles over access keys.** An application on EC2 should get permissions from an **instance profile (role)**, never from hard-coded keys.
3. **Least privilege.** Grant only the actions and resources required.
4. An explicit **Deny always wins** over any Allow. By default everything is implicitly denied.

### Policy evaluation in one breath

> Explicit Deny → wins. Otherwise, is there an Allow? If yes → allowed. If no → implicit deny.

### Identity-based vs resource-based policies

- **Identity-based** policies attach to users/groups/roles ("what can this identity do?").
- **Resource-based** policies attach to resources like S3 buckets, SQS queues, KMS keys ("who can access this resource?"). They include a `Principal` element.

### Cross-account access

To let account B access a resource in account A: create a **role in account A** that trusts account B, and let users in B **assume the role**. This is almost always the right answer over creating IAM users for outsiders.

### Exam triggers

- *"Application on EC2 needs to access S3"* → IAM **role** attached to the instance.
- *"Rotate credentials automatically / no long-term credentials"* → roles + STS.
- *"Grant a partner account access"* → cross-account role.
- *"Enforce MFA / password policy across many accounts"* → AWS Organizations + SCPs (Service Control Policies set the **maximum** permissions; they never grant).
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "Compute",
        "description": "EC2, serverless compute and containers.",
        "topics": [
            {
                "title": "Amazon EC2",
                "description": "Instances, purchasing options, placement groups and instance storage.",
                "lessons": [
                    {
                        "title": "EC2 Essentials and Purchasing Options",
                        "minutes": 12,
                        "content": """
## EC2 in a nutshell

**Amazon EC2** provides resizable virtual servers (instances). You choose an AMI (the OS + software image), an instance type (CPU/RAM ratio), storage, and a network placement.

### Purchasing options — a guaranteed exam topic

| Option | Best for | Discount |
|--------|----------|----------|
| On-Demand | Short, spiky, unpredictable workloads | none |
| Reserved Instances / Savings Plans (1–3 yr) | Steady-state workloads (e.g. a database server) | up to ~72% |
| Spot Instances | Fault-tolerant, interruptible jobs (batch, big data, CI) | up to ~90% |
| Dedicated Hosts | Licensing tied to physical sockets/cores; compliance | varies |

**Spot can be reclaimed by AWS with a 2-minute warning** — never use it for anything that can't tolerate interruption.

### Instance metadata & user data

- **User data** = a script that runs **once at first boot** (bootstrap).
- **Instance metadata** at `http://169.254.169.254/latest/meta-data/` lets an instance learn about itself (IP, role credentials, etc.).

### Placement groups

- **Cluster** — pack instances close together in one AZ: lowest latency, highest throughput; used for HPC. Risk: one AZ failure kills all.
- **Spread** — each instance on distinct hardware, max 7 instances per AZ per group: for a small number of critical instances.
- **Partition** — instances grouped into partitions on separate racks: for large distributed systems (Hadoop, Kafka, Cassandra).

### Security groups vs NACLs (quick preview)

- **Security groups** are **stateful** instance-level firewalls; allow rules only.
- **Network ACLs** are **stateless** subnet-level firewalls; allow *and* deny rules; evaluated by rule number.

### Exam triggers

- *"Lowest cost for a batch job that can be restarted"* → **Spot**.
- *"Steady 24/7 workload for 3 years"* → **Reserved / Savings Plan**.
- *"Tightly-coupled HPC needing low network latency"* → **Cluster placement group** (+ enhanced networking).
- *"Bootstrap software on launch"* → **user data** script.
""",
                    },
                ],
            },
            {
                "title": "Serverless Compute: Lambda & Friends",
                "description": "Lambda, API Gateway and Fargate — compute without servers to manage.",
                "lessons": [
                    {
                        "title": "AWS Lambda and the Serverless Pattern",
                        "minutes": 10,
                        "content": """
## Lambda fundamentals

**AWS Lambda** runs your code in response to events with zero server management. You pay only for invocation time (per ms) and memory.

Key limits worth memorizing:

- Max execution time: **15 minutes** (anything longer → ECS/Fargate/Batch or Step Functions).
- Memory: 128 MB – 10 GB (CPU scales with memory).
- Deployment package and `/tmp` storage limits exist; for big dependencies use **container images** (up to 10 GB) or **EFS mounts**.

### Common event sources

- **API Gateway / Application Load Balancer** → synchronous HTTP APIs.
- **S3 events** → e.g. create a thumbnail when an object is uploaded.
- **SQS / SNS / EventBridge** → asynchronous, decoupled processing.
- **DynamoDB Streams / Kinesis** → stream processing.

### The classic serverless web app

> CloudFront → S3 (static frontend) + API Gateway → Lambda → DynamoDB

This trio appears constantly: it is **highly available by default**, scales to zero, and has no servers to patch — the answer whenever the question stresses *"least operational overhead"*.

### Fargate vs Lambda vs EC2

- **Lambda** — event-driven, short tasks, spiky traffic, per-ms billing.
- **Fargate** — containers without managing EC2 hosts; long-running services; pick when the team already ships Docker images.
- **EC2** — full OS control, GPUs, special networking, or steady high utilization where reserved pricing wins.

### Exam triggers

- *"Process images as they're uploaded to S3"* → S3 event → Lambda.
- *"Runs for 4 hours"* → **not** Lambda (15-min cap) → Fargate/Batch.
- *"Unpredictable, spiky traffic, pay only for use"* → Lambda + API Gateway + DynamoDB.
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "Storage",
        "description": "Object, block and file storage — S3, EBS and EFS.",
        "topics": [
            {
                "title": "Amazon S3",
                "description": "Object storage: storage classes, lifecycle rules, security and replication.",
                "lessons": [
                    {
                        "title": "S3 Storage Classes and Lifecycle",
                        "minutes": 12,
                        "content": """
## S3 fundamentals

**Amazon S3** is object storage: you store objects (up to **5 TB** each) in globally-unique-named **buckets**. It offers **11 nines (99.999999999%) of durability** across all storage classes, and data in a Region is stored redundantly across multiple AZs (except One Zone classes).

### Storage classes — memorize this table

| Class | Use case | Notes |
|-------|----------|-------|
| S3 Standard | Frequently accessed data | default |
| S3 Intelligent-Tiering | Unknown/changing access patterns | auto-moves objects between tiers, no retrieval fee |
| S3 Standard-IA | Infrequent access, rapid retrieval | retrieval fee, 30-day min |
| S3 One Zone-IA | Re-creatable infrequent data | one AZ only — less available |
| Glacier Instant Retrieval | Archive, ms retrieval | quarterly access archives |
| Glacier Flexible Retrieval | Archive, minutes–hours | cheap |
| Glacier Deep Archive | Compliance archive, 12–48 h retrieval | cheapest |

### Lifecycle rules

Lifecycle policies **transition** objects between classes ("after 30 days → Standard-IA, after 90 days → Glacier") and **expire** them ("delete after 7 years"). This is the answer to nearly every *"reduce S3 cost over time"* question.

### Versioning & protection

- **Versioning** keeps every version of an object; deleting adds a *delete marker* instead of destroying data.
- **MFA Delete** requires MFA to permanently delete versions.
- **S3 Object Lock** (WORM) prevents deletion for a retention period — the answer for *"regulatory requirement that data cannot be modified or deleted"*.

### Security & access

- **Block Public Access** is on by default — keep it on.
- Grant access via **bucket policies** (resource-based) or IAM policies.
- **Pre-signed URLs** give time-limited access to a single object — the answer for *"let users download a private file temporarily"*.
- Default encryption with **SSE-S3** (AWS-managed keys) or **SSE-KMS** (audit trail + key control).

### Replication & performance

- **Cross-Region Replication (CRR)** — compliance / DR / lower latency in another Region (requires versioning).
- **Transfer Acceleration** — fast uploads from distant clients via edge locations.
- **Multipart upload** — recommended over 100 MB, required over 5 GB.
""",
                    },
                ],
            },
            {
                "title": "EBS & EFS",
                "description": "Block storage for one instance vs shared file storage for many.",
                "lessons": [
                    {
                        "title": "Block vs File: EBS and EFS",
                        "minutes": 10,
                        "content": """
## EBS — block storage for a single instance

**Amazon EBS** volumes are network-attached block devices for EC2. A volume lives in **one AZ** and (normally) attaches to **one instance at a time**.

### Volume types

| Type | What it's for |
|------|---------------|
| gp3 / gp2 (General Purpose SSD) | Boot volumes, most workloads |
| io1 / io2 (Provisioned IOPS SSD) | I/O-intensive databases; supports **Multi-Attach** (io1/io2 only) |
| st1 (Throughput HDD) | Big-data, log processing, streaming — large sequential I/O |
| sc1 (Cold HDD) | Cheapest; infrequently accessed throughput workloads |

**HDD volumes (st1/sc1) cannot be boot volumes.**

### Snapshots

- Snapshots are **incremental** backups stored in S3, and are the way to **move/copy volumes across AZs or Regions**.
- **Data Lifecycle Manager (DLM)** automates snapshot schedules.
- Snapshots of encrypted volumes are encrypted; you can encrypt an unencrypted volume by snapshotting → copying with encryption → restoring.

## EFS — shared POSIX file storage

**Amazon EFS** is a managed NFS file system that **thousands of EC2 instances across multiple AZs can mount simultaneously**. It scales automatically and you pay per GB used.

- Linux-only (NFS protocol). For Windows shared storage, use **Amazon FSx for Windows File Server**.
- For high-performance computing / Lustre workloads, use **FSx for Lustre**.
- **EFS-IA / lifecycle management** moves cold files to a cheaper tier automatically.

### Choosing between them — exam triggers

- *"Shared file system for a fleet of Linux instances in multiple AZs"* → **EFS**.
- *"Windows shared file storage / Active Directory integration"* → **FSx for Windows**.
- *"Database needing 50,000 IOPS on one instance"* → **io2 EBS**.
- *"Move a volume to another AZ"* → snapshot it, restore in the target AZ.
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "Databases",
        "description": "Relational and NoSQL managed databases.",
        "topics": [
            {
                "title": "RDS & Aurora",
                "description": "Managed relational databases, Multi-AZ vs read replicas, and Aurora's special powers.",
                "lessons": [
                    {
                        "title": "RDS: Multi-AZ vs Read Replicas",
                        "minutes": 11,
                        "content": """
## RDS basics

**Amazon RDS** runs managed relational engines (MySQL, PostgreSQL, MariaDB, Oracle, SQL Server) — AWS handles patching, backups and failover. You still choose instance size and storage.

### Multi-AZ vs Read Replicas — the #1 RDS exam topic

| | Multi-AZ | Read Replica |
|--|----------|--------------|
| Purpose | **High availability / failover** | **Read scaling** |
| Replication | Synchronous | Asynchronous |
| Readable? | No (standby is idle) | Yes |
| Failover | Automatic (~1–2 min), same endpoint | Manual promotion |
| Where | Same Region (different AZ) | Same AZ, cross-AZ, or **cross-Region** |

> *"Improve availability"* → **Multi-AZ**. *"Offload reporting/read traffic"* → **read replicas**. They are not mutually exclusive.

### Backups & encryption

- Automated backups enable **point-in-time recovery** (up to 35 days).
- Encryption at rest uses **KMS** and must be set **at creation** (to encrypt an existing DB: snapshot → copy snapshot encrypted → restore).

## Aurora

**Amazon Aurora** is AWS's cloud-native MySQL/PostgreSQL-compatible engine:

- Storage is replicated **6 ways across 3 AZs**, auto-grows to 128 TB.
- Up to **15 low-latency read replicas** with a single **reader endpoint** that load-balances them.
- Failover to a replica typically in ~30 seconds.
- **Aurora Serverless v2** auto-scales capacity — the answer for *"intermittent, unpredictable database workloads with minimal management"*.
- **Aurora Global Database** — sub-second cross-Region replication for global reads and fast regional DR.

### Exam triggers

- *"MySQL-compatible, highest performance and availability"* → Aurora.
- *"Database load is mostly reads"* → read replicas / Aurora reader endpoint.
- *"Survive AZ failure with no manual intervention"* → Multi-AZ.
- *"Caching layer for a relational DB"* → **ElastiCache** (Redis for persistence/HA features, Memcached for simple cache).
""",
                    },
                ],
            },
            {
                "title": "DynamoDB",
                "description": "Serverless NoSQL at any scale: keys, indexes, DAX and global tables.",
                "lessons": [
                    {
                        "title": "DynamoDB Essentials",
                        "minutes": 10,
                        "content": """
## What DynamoDB is

**DynamoDB** is a fully managed, serverless **NoSQL key-value/document** database with single-digit-millisecond latency at any scale. There are no servers, no patching, and it's highly available across 3 AZs by default.

### Core concepts

- **Partition key** (and optional **sort key**) determine how data is distributed and queried.
- **Capacity modes**: *Provisioned* (with optional auto scaling) or **On-Demand** (pay-per-request — the answer for *"unpredictable traffic, no capacity planning"*).
- **GSI (Global Secondary Index)** — query on alternative keys.
- **TTL** — auto-expire items (e.g. sessions) at no cost.

### Performance boosters

- **DAX (DynamoDB Accelerator)** — in-memory cache delivering **microsecond** reads, API-compatible with DynamoDB; the answer for *"read-heavy DynamoDB table needs microsecond latency with minimal code change"*.
- **DynamoDB Streams** — ordered change log; trigger Lambda on item changes (event-driven patterns, replication).

### Global & resilient

- **Global Tables** — multi-Region, **multi-active** replication: users read/write locally worldwide; the answer for *"globally distributed app needs local low-latency writes"*.
- **Point-in-time recovery (PITR)** and on-demand backups.

### DynamoDB vs RDS — picking in the exam

Choose **DynamoDB** when you see: *serverless, millisecond latency at massive scale, simple key-based access, unpredictable scale, shopping carts / sessions / gaming leaderboards / IoT*.

Choose **RDS/Aurora** when you see: *complex SQL joins, transactions across many tables, existing relational schema, reporting with ad-hoc queries*.
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "Networking & Content Delivery",
        "description": "VPC design, hybrid connectivity, DNS and CDN.",
        "topics": [
            {
                "title": "Amazon VPC",
                "description": "Subnets, routing, gateways, security groups vs NACLs, and VPC endpoints.",
                "lessons": [
                    {
                        "title": "VPC Building Blocks",
                        "minutes": 13,
                        "content": """
## Your private network in AWS

A **VPC** is a logically isolated network in one Region with a CIDR block you choose (e.g. `10.0.0.0/16`). Inside it you create **subnets**, each bound to **one AZ**.

### Public vs private subnets

- A **public subnet**'s route table has a route to an **Internet Gateway (IGW)**. Instances need public IPs to be reachable.
- A **private subnet** has no IGW route. For *outbound-only* internet (updates, APIs), route through a **NAT Gateway** that lives in a public subnet.
  - NAT Gateway is managed, scales automatically, and is **per-AZ** — deploy one per AZ for HA.

### Security layers

| | Security Group | Network ACL |
|--|----------------|-------------|
| Level | Instance (ENI) | Subnet |
| State | **Stateful** — return traffic auto-allowed | **Stateless** — must allow both directions |
| Rules | Allow only | Allow **and Deny**, numbered order |
| Typical use | Primary firewall | Extra subnet guard / block specific IPs |

> *"Block a specific IP address"* → **NACL deny rule** (security groups can't deny).

### Connecting privately to AWS services — VPC Endpoints

- **Gateway endpoints** — **S3 and DynamoDB only**; free; a route-table entry.
- **Interface endpoints (PrivateLink)** — most other services; an ENI with a private IP; hourly + data cost.

> *"Instances in private subnets must access S3 without traversing the internet"* → **Gateway VPC endpoint**.

### Connecting networks

- **VPC Peering** — 1:1 between VPCs; **not transitive**; no overlapping CIDRs.
- **Transit Gateway** — hub-and-spoke router for many VPCs + on-prem; the answer when *"hundreds of VPCs"* or *"simplify mesh connectivity"*.
- **Site-to-Site VPN** — IPsec over the internet to on-prem; quick, encrypted, variable latency.
- **Direct Connect** — dedicated private fiber to AWS; consistent latency/bandwidth; takes weeks–months. For encrypted DX, run a VPN over it.

### Exam triggers

- *"Private instances need outbound internet"* → NAT Gateway in a public subnet.
- *"Consistent low-latency hybrid connection"* → Direct Connect.
- *"Connect 200 VPCs"* → Transit Gateway.
""",
                    },
                ],
            },
            {
                "title": "Route 53 & CloudFront",
                "description": "DNS routing policies and the CloudFront CDN.",
                "lessons": [
                    {
                        "title": "DNS Routing Policies and CDN Patterns",
                        "minutes": 10,
                        "content": """
## Route 53 — more than DNS

**Route 53** is AWS's highly available DNS service. Beyond name resolution, its **routing policies** are exam gold:

| Policy | Routes traffic… |
|--------|-----------------|
| Simple | One record, no health checks |
| Weighted | By percentage (e.g. 90/10 canary releases) |
| Latency | To the Region with lowest latency for the user |
| Failover | Primary → secondary when health check fails (active-passive DR) |
| Geolocation | By the user's location (compliance, localization) |
| Multivalue | Up to 8 healthy records (poor-man's load balancing) |

- An **alias record** points to AWS resources (ALB, CloudFront, S3 website) and works at the zone apex (`example.com`) — prefer it over CNAME.

## CloudFront — the CDN

**CloudFront** caches content at hundreds of **edge locations** worldwide.

- **Origins**: S3 buckets, ALBs, API Gateway, any HTTP server.
- Lock an S3 origin to CloudFront only with **Origin Access Control (OAC)** — users can't bypass the CDN to hit the bucket.
- **Signed URLs / cookies** for paid/private content.
- HTTPS with **ACM certificates**; integrates with **AWS WAF** and **AWS Shield** for protection.

### CloudFront vs Global Accelerator

- **CloudFront** caches **content** (HTTP) at the edge → static sites, media, APIs with cacheable responses.
- **Global Accelerator** gives **static anycast IPs** and routes **TCP/UDP** over AWS's backbone → gaming, VoIP, non-HTTP, or when clients need fixed IPs. It does **not** cache.

### Exam triggers

- *"Serve static website globally with low latency"* → S3 + CloudFront.
- *"Active-passive DR between two Regions"* → Route 53 failover routing.
- *"Users must not access the S3 bucket directly"* → CloudFront + OAC.
- *"Static IP addresses for a global TCP application"* → Global Accelerator.
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "High Availability, Scaling & Decoupling",
        "description": "Load balancers, Auto Scaling, queues and topics.",
        "topics": [
            {
                "title": "ELB & Auto Scaling",
                "description": "Distributing traffic and matching capacity to demand.",
                "lessons": [
                    {
                        "title": "Load Balancers and Auto Scaling Groups",
                        "minutes": 11,
                        "content": """
## Elastic Load Balancing — pick the right one

| Type | Layer | Use when… |
|------|-------|-----------|
| **ALB** (Application) | 7 (HTTP/S) | Path/host-based routing, microservices, Lambda targets, WebSockets |
| **NLB** (Network) | 4 (TCP/UDP) | Millions of req/s, **static IP / Elastic IP**, extreme low latency |
| **GWLB** (Gateway) | 3 | Insert third-party firewalls/appliances inline |

- ALB routes by **path** (`/api/*`), **host** (`api.example.com`), headers, query strings.
- Health checks remove unhealthy targets automatically.
- For session-dependent apps, prefer **externalizing session state** (ElastiCache/DynamoDB) over sticky sessions.

## Auto Scaling Groups (ASG)

An ASG keeps the right number of EC2 instances running, spread across AZs, replacing failed ones automatically.

### Scaling policies

- **Target tracking** — keep a metric at a target (e.g. average CPU 50%) — simplest and usually the exam answer.
- **Step scaling** — add/remove instances based on alarm thresholds.
- **Scheduled scaling** — known traffic patterns (9 a.m. spike).
- **Predictive scaling** — ML-driven forecasts for cyclical traffic.

> The classic highly available web tier: **ALB → ASG across multiple AZs → instances in private subnets**. Stateless instances; state in DynamoDB/ElastiCache; static assets in S3+CloudFront.

### Exam triggers

- *"Route /api to one service and /images to another"* → ALB path-based routing.
- *"Whitelist a fixed IP at the customer's firewall"* → NLB (static IP).
- *"Handle daily traffic spike at 9 a.m."* → scheduled scaling.
- *"Maintain ~40% CPU automatically"* → target tracking.
""",
                    },
                ],
            },
            {
                "title": "Decoupling: SQS, SNS & EventBridge",
                "description": "Queues, pub/sub and event buses for resilient architectures.",
                "lessons": [
                    {
                        "title": "Queues and Topics",
                        "minutes": 10,
                        "content": """
## Why decouple?

Tightly coupled tiers fail together and must scale together. Putting a **queue** or **topic** between producers and consumers lets each side scale and fail independently — a recurring exam theme.

## SQS — the queue

- **Standard queues**: nearly unlimited throughput, **at-least-once** delivery, best-effort ordering.
- **FIFO queues**: **exactly-once** processing and strict ordering (lower throughput). Choose when the question says *"order must be preserved"* or *"no duplicates"*.
- Messages are pulled by consumers; **visibility timeout** hides a message while it's processed; failures land in a **dead-letter queue (DLQ)** after max receives.
- Retention up to 14 days; great buffer in front of workers or databases.
- Pairs perfectly with **ASG scaling on queue depth** and with **Lambda event source mappings**.

## SNS — pub/sub

- Push-based **topics** fan messages out to many subscribers at once: SQS queues, Lambda, HTTPS, email, SMS.
- The **fan-out pattern**: publish once to SNS → multiple SQS queues subscribe → independent services each get a copy. Answer for *"send the same event to several systems"*.

## EventBridge

- A serverless **event bus** with rich filtering rules, scheduling (cron), and direct integration with 200+ AWS services and SaaS partners. Choose it for *"react to AWS service events"* or building event-driven architectures across services.

### SQS vs SNS vs Kinesis quick test

- Buffer work for one consumer group → **SQS**.
- Broadcast to many consumers → **SNS** (often SNS→SQS fan-out).
- Real-time **streaming** with replay, ordering by shard, multiple readers of the same data → **Kinesis Data Streams**.
""",
                    },
                ],
            },
        ],
    },
    {
        "title": "Security & Monitoring",
        "description": "Encryption, secrets, and observability services.",
        "topics": [
            {
                "title": "Security Services & Encryption",
                "description": "KMS, Secrets Manager, WAF, Shield and friends.",
                "lessons": [
                    {
                        "title": "Encryption and Security Services",
                        "minutes": 10,
                        "content": """
## KMS — Key Management Service

**KMS** creates and controls encryption keys, integrated with almost every AWS service (S3, EBS, RDS, DynamoDB…).

- **AWS-managed keys** — free, automatic; you can't control rotation or policies.
- **Customer-managed keys (CMK)** — you control the key policy, rotation, and can audit every use in CloudTrail. Choose when the question says *"control / audit key usage"*.
- **Envelope encryption**: data is encrypted with a data key; the data key is encrypted with the KMS key.
- **CloudHSM** — dedicated, single-tenant hardware security modules for strict compliance (FIPS 140-2 Level 3) — when KMS isn't enough.

## Secrets vs parameters

- **Secrets Manager** — stores secrets with **automatic rotation** (built-in for RDS credentials). Paid.
- **SSM Parameter Store** — config values and secrets (SecureString); standard tier is free; **no native automatic rotation**.

> *"Automatically rotate database credentials"* → **Secrets Manager**.

## Perimeter protection

- **AWS WAF** — layer-7 firewall on CloudFront/ALB/API Gateway: SQL injection, XSS, IP rules, rate limiting.
- **AWS Shield Standard** — free DDoS protection for everyone; **Shield Advanced** adds bigger-attack protection, cost protection and a response team.
- **AWS Certificate Manager (ACM)** — free public TLS certs with auto-renewal for ALB/CloudFront/API Gateway.

## Detection services

- **GuardDuty** — intelligent threat detection from logs (CloudTrail, VPC Flow, DNS).
- **Inspector** — vulnerability scanning for EC2, ECR images, Lambda.
- **Macie** — finds **sensitive data (PII) in S3**.

> Match the keyword: *threats* → GuardDuty, *vulnerabilities* → Inspector, *PII in S3* → Macie.
""",
                    },
                ],
            },
            {
                "title": "CloudWatch & CloudTrail",
                "description": "Metrics, logs, alarms, and the API audit trail.",
                "lessons": [
                    {
                        "title": "Observability: CloudWatch vs CloudTrail vs Config",
                        "minutes": 9,
                        "content": """
## CloudWatch — performance monitoring

- **Metrics** from every AWS service; custom metrics from your apps. EC2 **memory usage is NOT a default metric** — you need the CloudWatch agent.
- **Alarms** trigger actions: SNS notifications, Auto Scaling policies, EC2 recover/stop.
- **Logs** — centralize application and service logs; metric filters turn log patterns into metrics; subscription filters stream logs onward.
- **EventBridge** (formerly CloudWatch Events) reacts to state changes and schedules.
- Default EC2 monitoring is 5-minute intervals; **detailed monitoring** = 1 minute.

## CloudTrail — the audit log

CloudTrail records **who did what, when, from where** — every API call (console, CLI, SDK) in the account.

> *"Who deleted the S3 bucket?"*, *"Audit all API activity"* → **CloudTrail**.

- Management events on by default (90-day history); create a **trail** to keep logs in S3 long-term.
- Log file **integrity validation** proves logs weren't tampered with.

## AWS Config — compliance over time

Config records **resource configurations and their history**, and evaluates them against **rules** (e.g. "no security group allows 0.0.0.0/0 on port 22", "all EBS volumes encrypted"). It can auto-remediate via SSM.

### The three-way distinction the exam loves

| Question keyword | Service |
|------------------|---------|
| Performance, metrics, alarms, logs | **CloudWatch** |
| API activity, who-did-what audit | **CloudTrail** |
| Resource configuration compliance / history | **AWS Config** |
""",
                    },
                ],
            },
        ],
    },
]

# ---------------------------------------------------------------------------
# Question bank: (topic_slug, difficulty, question, [(choice, is_correct)...], explanation)
# Topic slug is the slugified topic title.
# ---------------------------------------------------------------------------

QUESTIONS = [
    # --- Global infrastructure & WAF ---
    ("aws-global-infrastructure-well-architected-framework", "easy",
     "A company wants its application to remain available even if an entire AWS data center fails. What is the MOST appropriate design decision?",
     [("Deploy the application across multiple Availability Zones", True),
      ("Deploy the application in a single AZ with larger instances", False),
      ("Use multiple edge locations", False),
      ("Enable detailed monitoring on all instances", False)],
     "Availability Zones are physically separate data centers within a Region. Spanning multiple AZs protects against the failure of any single data center."),
    ("aws-global-infrastructure-well-architected-framework", "medium",
     "Which AWS components are used by CloudFront to deliver content with low latency to users around the world?",
     [("Edge locations", True),
      ("Availability Zones", False),
      ("Local Regions", False),
      ("Transit Gateways", False)],
     "CloudFront caches content at edge locations, which are far more numerous than Regions and sit close to end users."),
    ("aws-global-infrastructure-well-architected-framework", "medium",
     "A solutions architect must design a workload that survives the failure of an entire AWS Region. Which approach satisfies this requirement?",
     [("Deploy the stack to a second Region with Route 53 failover routing", True),
      ("Use an Auto Scaling group across three Availability Zones", False),
      ("Enable RDS Multi-AZ", False),
      ("Use larger EC2 instances with EBS-optimized networking", False)],
     "Multi-AZ designs survive AZ failure but not Region failure. Surviving a regional outage requires deploying to another Region and failing over, e.g. with Route 53 failover routing."),
    ("aws-global-infrastructure-well-architected-framework", "easy",
     "Which pillar of the Well-Architected Framework focuses on the ability of a workload to recover from infrastructure disruptions?",
     [("Reliability", True),
      ("Performance Efficiency", False),
      ("Cost Optimization", False),
      ("Operational Excellence", False)],
     "The Reliability pillar covers recovery from failure, fault isolation, and meeting demand."),

    # --- IAM ---
    ("identity-access-management-iam", "easy",
     "An application running on an EC2 instance needs to read objects from an S3 bucket. What is the MOST secure way to grant access?",
     [("Attach an IAM role to the instance via an instance profile", True),
      ("Store an IAM user's access keys in the application's config file", False),
      ("Make the S3 bucket public and restrict by IP", False),
      ("Embed root account credentials as environment variables", False)],
     "IAM roles provide temporary, automatically rotated credentials to the instance. Long-term access keys on disk are a security risk and never the right exam answer."),
    ("identity-access-management-iam", "medium",
     "An IAM user belongs to a group whose policy allows s3:* on a bucket, but another attached policy explicitly denies s3:DeleteObject. What happens when the user tries to delete an object?",
     [("The request is denied because an explicit Deny always overrides an Allow", True),
      ("The request is allowed because the Allow was attached first", False),
      ("The request is allowed because group policies take precedence", False),
      ("The result depends on which policy has the higher version number", False)],
     "IAM evaluation: an explicit Deny in any applicable policy always wins over any Allow."),
    ("identity-access-management-iam", "medium",
     "A company needs to give a partner's AWS account temporary access to resources in its own account. What is the recommended approach?",
     [("Create a cross-account IAM role that the partner account can assume", True),
      ("Create an IAM user and email the access keys to the partner", False),
      ("Share the root account password over a secure channel", False),
      ("Make the resources public for the duration of the project", False)],
     "Cross-account roles with STS temporary credentials are the standard, secure pattern for granting another account access."),
    ("identity-access-management-iam", "hard",
     "Which statement about Service Control Policies (SCPs) in AWS Organizations is correct?",
     [("SCPs set the maximum available permissions but never grant permissions themselves", True),
      ("SCPs grant permissions directly to member-account users", False),
      ("SCPs apply only to the management (root) account", False),
      ("SCPs replace IAM policies in member accounts", False)],
     "SCPs are guardrails: a user's effective permissions are the intersection of IAM policies and SCPs. SCPs never grant access on their own, and they do not affect the management account."),
    ("identity-access-management-iam", "easy",
     "Which IAM identity should be used to grant permissions to an AWS Lambda function?",
     [("An IAM role (execution role)", True),
      ("An IAM group", False),
      ("An IAM user with access keys stored in the function", False),
      ("The account root user", False)],
     "Lambda functions assume an execution role to obtain temporary credentials. Groups cannot be principals and embedding keys is insecure."),

    # --- EC2 ---
    ("amazon-ec2", "easy",
     "A nightly batch-processing job can be stopped and restarted at any time without impact. Which EC2 purchasing option is MOST cost-effective?",
     [("Spot Instances", True),
      ("On-Demand Instances", False),
      ("Reserved Instances", False),
      ("Dedicated Hosts", False)],
     "Spot offers up to ~90% discount for workloads that tolerate interruption — ideal for restartable batch jobs."),
    ("amazon-ec2", "medium",
     "A tightly coupled high-performance computing (HPC) application requires the lowest possible network latency between instances. Which placement strategy should be used?",
     [("Cluster placement group in a single AZ", True),
      ("Spread placement group across multiple AZs", False),
      ("Partition placement group across Regions", False),
      ("Auto Scaling group with instances in three AZs", False)],
     "Cluster placement groups pack instances physically close together in one AZ, minimizing latency and maximizing throughput for HPC."),
    ("amazon-ec2", "medium",
     "How can a solutions architect ensure software is installed and configured automatically when an EC2 instance first launches?",
     [("Provide a user data script at launch", True),
      ("Query the instance metadata service", False),
      ("Attach an Elastic IP address", False),
      ("Enable termination protection", False)],
     "User data scripts run once at first boot and are the standard way to bootstrap instances."),
    ("amazon-ec2", "medium",
     "Which statement about security groups is TRUE?",
     [("They are stateful: response traffic to an allowed request is automatically allowed", True),
      ("They support explicit deny rules", False),
      ("They are evaluated in numbered rule order", False),
      ("They apply at the subnet level", False)],
     "Security groups are stateful, instance-level firewalls with allow rules only. Numbered allow/deny rules at subnet level describe NACLs."),
    ("amazon-ec2", "easy",
     "A database server will run continuously for the next three years. Which purchasing option offers the largest savings while guaranteeing capacity pricing?",
     [("A 3-year Reserved Instance or Savings Plan", True),
      ("On-Demand", False),
      ("Spot", False),
      ("Hourly Dedicated Host", False)],
     "Steady, predictable, long-running workloads are the textbook case for Reserved Instances / Savings Plans."),

    # --- Lambda / serverless ---
    ("serverless-compute-lambda-friends", "easy",
     "Each time an image is uploaded to an S3 bucket, a thumbnail must be generated automatically with minimal operational overhead. Which solution is best?",
     [("Configure an S3 event notification to invoke a Lambda function", True),
      ("Run a cron job on an EC2 instance that polls the bucket", False),
      ("Use AWS Batch with a scheduled job every minute", False),
      ("Enable S3 Transfer Acceleration", False)],
     "S3 event notifications trigger Lambda directly — event-driven, serverless, and no infrastructure to manage."),
    ("serverless-compute-lambda-friends", "medium",
     "A data-processing task runs for approximately 4 hours. Why is AWS Lambda unsuitable, and what is a better serverless option?",
     [("Lambda's maximum execution time is 15 minutes; use AWS Fargate instead", True),
      ("Lambda cannot access S3; use EC2 instead", False),
      ("Lambda requires server management; use Elastic Beanstalk", False),
      ("Lambda only supports Python; use ECS on EC2", False)],
     "Lambda functions time out after 15 minutes. Long-running containerized tasks fit Fargate (or AWS Batch)."),
    ("serverless-compute-lambda-friends", "medium",
     "A startup expects highly unpredictable, spiky traffic for its new API and wants to pay only for what it uses with no servers to manage. Which architecture fits best?",
     [("API Gateway + Lambda + DynamoDB", True),
      ("ALB + EC2 Auto Scaling + RDS", False),
      ("CloudFront + EC2 + EBS", False),
      ("NLB + ECS on EC2 + Aurora", False)],
     "The fully serverless trio scales to zero, scales up instantly, and bills per request — perfect for unpredictable traffic with minimal ops."),

    # --- S3 ---
    ("amazon-s3", "easy",
     "Compliance data must be retained for 7 years and is accessed at most once a year, with retrieval time of up to 24 hours being acceptable. Which storage class is MOST cost-effective?",
     [("S3 Glacier Deep Archive", True),
      ("S3 Standard", False),
      ("S3 Intelligent-Tiering", False),
      ("S3 One Zone-IA", False)],
     "Glacier Deep Archive is the cheapest class, designed for long-term compliance archives with 12–48 hour retrieval."),
    ("amazon-s3", "medium",
     "A web application must let authenticated users download private files directly from S3 for a limited time without making the bucket public. What should the architect use?",
     [("Pre-signed URLs generated by the application", True),
      ("A bucket policy granting public read", False),
      ("S3 Transfer Acceleration", False),
      ("Cross-Region Replication", False)],
     "Pre-signed URLs grant time-limited access to specific objects using the signer's credentials — the standard pattern for temporary private downloads."),
    ("amazon-s3", "medium",
     "Object access patterns for a data lake are unknown and change over time. Which storage class optimizes cost automatically without retrieval fees or operational effort?",
     [("S3 Intelligent-Tiering", True),
      ("S3 Standard-IA", False),
      ("S3 Glacier Flexible Retrieval", False),
      ("S3 One Zone-IA", False)],
     "Intelligent-Tiering automatically moves objects between access tiers based on usage, with no retrieval fees — built for unknown/changing access patterns."),
    ("amazon-s3", "medium",
     "A regulator requires that audit logs stored in S3 cannot be modified or deleted by anyone for 5 years. Which feature meets the requirement?",
     [("S3 Object Lock in compliance mode", True),
      ("S3 Versioning alone", False),
      ("Bucket policy denying deletes", False),
      ("Server-side encryption with KMS", False)],
     "Object Lock in compliance mode enforces WORM (write once, read many) — even the root user cannot delete objects during retention."),
    ("amazon-s3", "easy",
     "Which feature protects against accidental object deletion by keeping prior copies and inserting delete markers instead of destroying data?",
     [("S3 Versioning", True),
      ("Lifecycle expiration", False),
      ("Multipart upload", False),
      ("S3 Inventory", False)],
     "With versioning enabled, deletes create a delete marker and old versions remain recoverable."),
    ("amazon-s3", "hard",
     "A company must store data in two Regions for disaster recovery, and the copy must be encrypted and happen automatically. What should be configured?",
     [("Cross-Region Replication with versioning enabled on both buckets", True),
      ("S3 Transfer Acceleration between buckets", False),
      ("A lifecycle rule transitioning objects to another Region", False),
      ("An EventBridge rule that emails new objects to the DR team", False)],
     "CRR automatically and asynchronously replicates objects to a bucket in another Region; both buckets must have versioning enabled. Lifecycle rules change storage class, not Region."),

    # --- EBS/EFS ---
    ("ebs-efs", "easy",
     "A fleet of Linux EC2 instances across three Availability Zones must share the same POSIX file system concurrently. Which service should be used?",
     [("Amazon EFS", True),
      ("Amazon EBS with Multi-Attach", False),
      ("Instance store volumes", False),
      ("S3 with the AWS CLI", False)],
     "EFS is a managed NFS file system mountable by thousands of instances across AZs. EBS Multi-Attach is limited to io1/io2 within a single AZ."),
    ("ebs-efs", "medium",
     "How can an existing unencrypted EBS volume be encrypted?",
     [("Snapshot the volume, copy the snapshot with encryption enabled, and restore from the encrypted copy", True),
      ("Toggle the encryption setting on the volume", False),
      ("Attach the volume to a Nitro instance, which encrypts it automatically", False),
      ("Enable default encryption, which retroactively encrypts all volumes", False)],
     "Encryption cannot be enabled in place. The standard path is snapshot → encrypted copy → restore (or create an encrypted volume from the copy)."),
    ("ebs-efs", "medium",
     "A relational database on EC2 requires sustained 60,000 IOPS on a single volume. Which EBS volume type should be selected?",
     [("io2 (Provisioned IOPS SSD)", True),
      ("gp3 (General Purpose SSD)", False),
      ("st1 (Throughput Optimized HDD)", False),
      ("sc1 (Cold HDD)", False)],
     "Provisioned IOPS (io1/io2) volumes are designed for I/O-intensive databases needing tens of thousands of consistent IOPS."),
    ("ebs-efs", "medium",
     "Windows-based applications need a shared file system integrated with Active Directory. Which AWS service fits?",
     [("Amazon FSx for Windows File Server", True),
      ("Amazon EFS", False),
      ("Amazon FSx for Lustre", False),
      ("EBS gp3 volumes", False)],
     "FSx for Windows provides SMB file shares with AD integration. EFS is NFS/Linux-oriented; FSx for Lustre targets HPC."),

    # --- RDS/Aurora ---
    ("rds-aurora", "easy",
     "What is the PRIMARY purpose of RDS Multi-AZ deployments?",
     [("High availability through synchronous standby failover", True),
      ("Scaling read traffic across replicas", False),
      ("Reducing storage costs", False),
      ("Cross-Region disaster recovery", False)],
     "Multi-AZ maintains a synchronous standby in another AZ and fails over automatically. It does not serve reads — that's what read replicas are for."),
    ("rds-aurora", "medium",
     "An application's RDS MySQL database is overwhelmed by reporting queries. Which change offloads the read traffic with minimal application disruption?",
     [("Create read replicas and direct reporting queries to them", True),
      ("Enable Multi-AZ and send reports to the standby", False),
      ("Convert the database to DynamoDB", False),
      ("Increase the backup retention period", False)],
     "Read replicas use asynchronous replication and are readable — ideal for offloading reads. The Multi-AZ standby cannot serve queries."),
    ("rds-aurora", "medium",
     "Which Aurora feature provides a single endpoint that automatically load-balances connections across up to 15 read replicas?",
     [("The reader endpoint", True),
      ("The cluster parameter group", False),
      ("Aurora Global Database", False),
      ("Database Activity Streams", False)],
     "Aurora's reader endpoint distributes read connections across all replicas in the cluster."),
    ("rds-aurora", "hard",
     "A development database is used only a few hours per day with unpredictable timing. The team wants MySQL compatibility and minimal cost and management. What is the BEST choice?",
     [("Aurora Serverless v2", True),
      ("RDS MySQL on a large reserved instance", False),
      ("MySQL on EC2 with Spot instances", False),
      ("RDS Multi-AZ with two standbys", False)],
     "Aurora Serverless scales capacity automatically (down when idle) and is purpose-built for intermittent, unpredictable workloads."),
    ("rds-aurora", "medium",
     "Read-heavy traffic is overwhelming a relational database, and the same queries repeat frequently. Which service adds an in-memory caching layer?",
     [("Amazon ElastiCache", True),
      ("Amazon Redshift", False),
      ("AWS Storage Gateway", False),
      ("Amazon Athena", False)],
     "ElastiCache (Redis or Memcached) caches frequent query results in memory, cutting database load and latency."),

    # --- DynamoDB ---
    ("dynamodb", "easy",
     "Which DynamoDB capacity mode should be chosen for a new application with completely unpredictable traffic and no capacity planning?",
     [("On-Demand", True),
      ("Provisioned without auto scaling", False),
      ("Provisioned with reserved capacity", False),
      ("Standard-IA table class", False)],
     "On-Demand mode bills per request and instantly accommodates unpredictable workloads with zero capacity planning."),
    ("dynamodb", "medium",
     "A read-heavy DynamoDB-backed application needs microsecond read latency with minimal code changes. What should be added?",
     [("DynamoDB Accelerator (DAX)", True),
      ("An ElastiCache Memcached cluster", False),
      ("A Global Secondary Index", False),
      ("DynamoDB Streams", False)],
     "DAX is an API-compatible, in-memory cache for DynamoDB delivering microsecond reads — minimal code change compared to integrating a separate cache."),
    ("dynamodb", "medium",
     "A global application requires users in every continent to read AND write data locally with low latency. Which DynamoDB feature satisfies this?",
     [("Global Tables", True),
      ("Cross-Region read replicas", False),
      ("DAX in each Region", False),
      ("Point-in-time recovery", False)],
     "Global Tables provide multi-Region, multi-active replication so every Region accepts local reads and writes."),
    ("dynamodb", "medium",
     "User session records should be deleted automatically 30 minutes after creation, at no extra cost. Which DynamoDB feature does this?",
     [("Time to Live (TTL)", True),
      ("DynamoDB Streams", False),
      ("A scheduled Lambda that scans and deletes", False),
      ("Point-in-time recovery", False)],
     "TTL expires items automatically based on a timestamp attribute, free of charge — ideal for sessions and temporary data."),

    # --- VPC ---
    ("amazon-vpc", "easy",
     "EC2 instances in a private subnet must download OS updates from the internet, but must not be reachable from the internet. What should the architect deploy?",
     [("A NAT Gateway in a public subnet with a route from the private subnet", True),
      ("An Internet Gateway attached directly to the private subnet", False),
      ("An Elastic IP on each private instance", False),
      ("A VPC peering connection", False)],
     "A NAT Gateway enables outbound-only internet access for private subnets. It lives in a public subnet, and the private route table points 0.0.0.0/0 at it."),
    ("amazon-vpc", "medium",
     "Instances in private subnets must access S3 without traffic traversing the internet, at no additional data processing cost. Which option fits?",
     [("A Gateway VPC endpoint for S3", True),
      ("An Interface VPC endpoint for S3", False),
      ("A NAT Gateway", False),
      ("AWS Direct Connect", False)],
     "Gateway endpoints (S3 and DynamoDB only) are free route-table entries that keep traffic on the AWS network. Interface endpoints and NAT Gateways incur charges."),
    ("amazon-vpc", "medium",
     "A security team must block all traffic from a specific malicious IP address to a subnet. Which mechanism supports this?",
     [("A network ACL deny rule", True),
      ("A security group deny rule", False),
      ("Route table blackhole entry to the IGW", False),
      ("Disabling DNS resolution in the VPC", False)],
     "NACLs support explicit deny rules at the subnet level. Security groups can only allow."),
    ("amazon-vpc", "hard",
     "A company has 150 VPCs and an on-premises data center, and wants to simplify connectivity into a hub-and-spoke model. Which service should it use?",
     [("AWS Transit Gateway", True),
      ("Full-mesh VPC peering", False),
      ("One Site-to-Site VPN per VPC pair", False),
      ("CloudFront origin failover", False)],
     "Transit Gateway acts as a central router connecting many VPCs and on-prem networks; peering is non-transitive and unmanageable at that scale."),
    ("amazon-vpc", "medium",
     "An enterprise needs a dedicated, consistent, low-latency private network connection between its data center and AWS. Which service provides this?",
     [("AWS Direct Connect", True),
      ("Site-to-Site VPN", False),
      ("AWS Client VPN", False),
      ("Internet Gateway", False)],
     "Direct Connect is a dedicated physical link offering consistent bandwidth and latency. VPNs run over the public internet, so performance varies."),

    # --- Route 53 / CloudFront ---
    ("route-53-cloudfront", "easy",
     "Which Route 53 routing policy implements an active-passive disaster recovery design across two Regions?",
     [("Failover routing with health checks", True),
      ("Weighted routing 50/50", False),
      ("Geolocation routing", False),
      ("Simple routing", False)],
     "Failover routing sends traffic to the primary while healthy and shifts to the secondary when the health check fails — classic active-passive DR."),
    ("route-53-cloudfront", "medium",
     "A team wants to send 10% of traffic to a new application version and 90% to the current version. Which routing policy applies?",
     [("Weighted routing", True),
      ("Latency-based routing", False),
      ("Multivalue answer routing", False),
      ("Failover routing", False)],
     "Weighted routing splits traffic by assigned weights — the standard DNS-level canary pattern."),
    ("route-53-cloudfront", "medium",
     "Users must not be able to bypass CloudFront and fetch objects directly from the S3 origin. How should this be enforced?",
     [("Use Origin Access Control and a bucket policy allowing only CloudFront", True),
      ("Enable S3 Transfer Acceleration", False),
      ("Make the bucket public but obfuscate object names", False),
      ("Put the bucket behind an ALB", False)],
     "OAC (successor to OAI) lets the bucket policy grant access exclusively to the CloudFront distribution, blocking direct access."),
    ("route-53-cloudfront", "hard",
     "A global gaming platform uses custom TCP protocols and needs static IP addresses plus the fastest, most consistent routing over the AWS backbone. Which service fits?",
     [("AWS Global Accelerator", True),
      ("Amazon CloudFront", False),
      ("Route 53 latency routing alone", False),
      ("An ALB with Elastic IPs", False)],
     "Global Accelerator provides two static anycast IPs and routes TCP/UDP over AWS's network. CloudFront is for cacheable HTTP content, and ALBs don't support Elastic IPs."),

    # --- ELB / ASG ---
    ("elb-auto-scaling", "easy",
     "An application needs to route requests for /api/* to one target group and /images/* to another. Which load balancer supports this?",
     [("Application Load Balancer", True),
      ("Network Load Balancer", False),
      ("Gateway Load Balancer", False),
      ("Classic Load Balancer", False)],
     "Path-based (and host-based) routing is a layer-7 feature of the ALB."),
    ("elb-auto-scaling", "medium",
     "A customer's firewall team requires the application's load balancer to expose fixed IP addresses. Which load balancer should be used?",
     [("Network Load Balancer with Elastic IPs", True),
      ("Application Load Balancer", False),
      ("Classic Load Balancer", False),
      ("CloudFront distribution", False)],
     "NLB supports static and Elastic IP addresses per AZ. ALB IPs change over time."),
    ("elb-auto-scaling", "easy",
     "Which Auto Scaling policy keeps average CPU utilization of a fleet at approximately 50% with the least configuration effort?",
     [("Target tracking scaling", True),
      ("Step scaling", False),
      ("Scheduled scaling", False),
      ("Manual scaling", False)],
     "Target tracking automatically adjusts capacity to hold a chosen metric at a target value — the simplest policy."),
    ("elb-auto-scaling", "medium",
     "A web application experiences a predictable traffic surge every weekday at 9:00 AM. How should capacity be prepared MOST effectively?",
     [("Scheduled scaling actions that add instances shortly before 9:00 AM", True),
      ("A larger minimum capacity 24/7", False),
      ("Manual scaling by the operations team each morning", False),
      ("Reducing the health check grace period", False)],
     "Known time-based patterns are exactly what scheduled scaling is for; running extra capacity 24/7 wastes money."),
    ("elb-auto-scaling", "hard",
     "A stateful web app stores user sessions on each instance, causing errors when Auto Scaling replaces instances. What is the BEST architectural fix?",
     [("Externalize session state to ElastiCache or DynamoDB and keep instances stateless", True),
      ("Enable sticky sessions and disable scale-in forever", False),
      ("Use a single large instance without Auto Scaling", False),
      ("Snapshot instances before termination", False)],
     "Stateless instances are the core of elastic design: move shared state to a fast external store so any instance can serve any request."),

    # --- SQS/SNS ---
    ("decoupling-sqs-sns-eventbridge", "easy",
     "A web tier passes work to a processing tier. During spikes the processing tier is overwhelmed and requests are lost. What should be introduced?",
     [("An SQS queue between the tiers to buffer requests", True),
      ("A larger web tier", False),
      ("Route 53 weighted routing", False),
      ("A CloudFront distribution", False)],
     "A queue decouples producers from consumers and absorbs bursts; workers process at their own pace and nothing is lost."),
    ("decoupling-sqs-sns-eventbridge", "medium",
     "An order-processing system must process messages exactly once and strictly in the order received. Which service configuration is required?",
     [("SQS FIFO queue", True),
      ("SQS Standard queue", False),
      ("SNS standard topic", False),
      ("Kinesis Data Firehose", False)],
     "FIFO queues guarantee ordering and exactly-once processing. Standard queues are at-least-once with best-effort ordering."),
    ("decoupling-sqs-sns-eventbridge", "medium",
     "When a new order event occurs, three independent microservices (billing, shipping, analytics) must each receive a copy. Which pattern fits?",
     [("Publish to an SNS topic with an SQS queue subscribed per service (fan-out)", True),
      ("One SQS queue that all three services poll", False),
      ("Three EC2 cron jobs polling the database", False),
      ("A single Lambda invoked synchronously by each service", False)],
     "SNS→SQS fan-out delivers a copy of each message to every subscribed queue; a single shared queue would give each message to only one consumer."),
    ("decoupling-sqs-sns-eventbridge", "medium",
     "Messages that repeatedly fail processing should be isolated for later analysis instead of being retried forever. Which SQS feature enables this?",
     [("A dead-letter queue with a maxReceiveCount", True),
      ("Long polling", False),
      ("Visibility timeout of zero", False),
      ("Message deduplication ID", False)],
     "After a message is received more than maxReceiveCount times, SQS moves it to the configured dead-letter queue for inspection."),

    # --- Security services ---
    ("security-services-encryption", "easy",
     "Database credentials used by an application must be rotated automatically every 30 days. Which service natively supports this?",
     [("AWS Secrets Manager", True),
      ("SSM Parameter Store standard tier", False),
      ("AWS KMS", False),
      ("AWS Certificate Manager", False)],
     "Secrets Manager provides built-in automatic rotation (with native RDS support). Parameter Store has no native rotation."),
    ("security-services-encryption", "medium",
     "A security team must audit every use of the encryption key protecting sensitive S3 data and control its key policy. Which option meets this?",
     [("A customer-managed KMS key (SSE-KMS)", True),
      ("SSE-S3 with AWS-managed keys", False),
      ("Client-side ZIP encryption", False),
      ("S3 bucket versioning", False)],
     "Customer-managed KMS keys give full control of key policies and rotation, and every key use is logged in CloudTrail. SSE-S3 offers no key-level control or per-use audit."),
    ("security-services-encryption", "medium",
     "Which service protects a public web application behind CloudFront from SQL injection and cross-site scripting attacks?",
     [("AWS WAF", True),
      ("AWS Shield Standard", False),
      ("Amazon GuardDuty", False),
      ("Amazon Inspector", False)],
     "WAF is a layer-7 firewall with managed rules for SQLi and XSS. Shield handles DDoS, GuardDuty detects threats, Inspector finds vulnerabilities."),
    ("security-services-encryption", "medium",
     "A company must discover whether any personally identifiable information (PII) is stored in its S3 buckets. Which service does this?",
     [("Amazon Macie", True),
      ("Amazon GuardDuty", False),
      ("AWS Config", False),
      ("Amazon Detective", False)],
     "Macie uses machine learning to discover and classify sensitive data such as PII in S3."),
    ("security-services-encryption", "hard",
     "A workload requires encryption keys stored in dedicated, single-tenant FIPS 140-2 Level 3 validated hardware that the customer exclusively controls. Which service is required?",
     [("AWS CloudHSM", True),
      ("AWS KMS with customer-managed keys", False),
      ("AWS Secrets Manager", False),
      ("SSE-S3", False)],
     "CloudHSM provides dedicated hardware security modules under the customer's exclusive control, meeting FIPS 140-2 Level 3 requirements that multi-tenant KMS cannot."),

    # --- CloudWatch/CloudTrail ---
    ("cloudwatch-cloudtrail", "easy",
     "An administrator must determine which IAM user deleted a production S3 bucket last week. Which service provides this information?",
     [("AWS CloudTrail", True),
      ("Amazon CloudWatch", False),
      ("AWS Config", False),
      ("AWS Trusted Advisor", False)],
     "CloudTrail records every API call — who, what, when, from where. This 'who did it' question is the classic CloudTrail trigger."),
    ("cloudwatch-cloudtrail", "medium",
     "Memory utilization of EC2 instances must be graphed in CloudWatch. What is required?",
     [("Install the CloudWatch agent to publish memory as a custom metric", True),
      ("Enable detailed monitoring", False),
      ("Nothing — memory is a default metric", False),
      ("Enable EBS-optimized mode", False)],
     "Memory is not visible to the hypervisor, so it is not a default metric; the CloudWatch agent (or custom metrics) is required. Detailed monitoring only changes the interval to 1 minute."),
    ("cloudwatch-cloudtrail", "medium",
     "A compliance team needs an alert whenever any security group is changed, and a history of all configuration changes to resources. Which service is designed for this?",
     [("AWS Config", True),
      ("Amazon CloudWatch metrics", False),
      ("AWS X-Ray", False),
      ("Amazon Inspector", False)],
     "Config tracks resource configuration changes over time and evaluates them against compliance rules, with notifications on change."),
    ("cloudwatch-cloudtrail", "medium",
     "Application logs from hundreds of EC2 instances must be centralized, searched, and turned into metric-based alarms. Which combination achieves this?",
     [("CloudWatch agent shipping to CloudWatch Logs with metric filters and alarms", True),
      ("CloudTrail trails with S3 lifecycle rules", False),
      ("VPC Flow Logs to S3", False),
      ("AWS Config rules with SNS", False)],
     "CloudWatch Logs centralizes application logs; metric filters extract patterns into metrics which drive alarms."),
]


class Command(BaseCommand):
    help = "Seed the AWS Solutions Architect Associate (SAA-C03) course content and question bank."

    def handle(self, *args, **options):
        course, created = Course.objects.update_or_create(
            slug="aws-saa",
            defaults={
                "title": "AWS Certified Solutions Architect – Associate",
                "tagline": "Master AWS architecture and pass the SAA-C03 exam with text-first lessons and exam-style practice.",
                "description": (
                    "A complete, text-based preparation course for the AWS Certified Solutions "
                    "Architect – Associate (SAA-C03) exam. Learn AWS core services — compute, "
                    "storage, databases, networking, security and more — through dense, focused "
                    "lessons, then validate your knowledge with topic quizzes and full timed mock exams."
                ),
                "certification_name": "AWS SAA-C03",
                "level": "intermediate",
                "icon": "☁️",
                "accent_color": "#f59e0b",
                "estimated_hours": 25,
                "mock_exam_question_count": 20,
                "mock_exam_duration_minutes": 40,
                "passing_score_percent": 72,
                "is_published": True,
            },
        )
        self.stdout.write(
            self.style.SUCCESS(f"Course {'created' if created else 'updated'}: {course.title}")
        )

        topic_by_slug = {}
        for m_order, module_data in enumerate(CURRICULUM):
            module, _ = Module.objects.update_or_create(
                course=course,
                title=module_data["title"],
                defaults={"description": module_data["description"], "order": m_order},
            )
            for t_order, topic_data in enumerate(module_data["topics"]):
                topic, _ = Topic.objects.update_or_create(
                    module=module,
                    slug=slugify(topic_data["title"]),
                    defaults={
                        "title": topic_data["title"],
                        "description": topic_data["description"],
                        "order": t_order,
                    },
                )
                topic_by_slug[topic.slug] = topic
                for l_order, lesson_data in enumerate(topic_data["lessons"]):
                    Lesson.objects.update_or_create(
                        topic=topic,
                        slug=slugify(lesson_data["title"]),
                        defaults={
                            "title": lesson_data["title"],
                            "content": lesson_data["content"].strip(),
                            "order": l_order,
                            "estimated_minutes": lesson_data["minutes"],
                        },
                    )

        lesson_total = Lesson.objects.filter(topic__module__course=course).count()
        self.stdout.write(self.style.SUCCESS(f"Curriculum: {len(topic_by_slug)} topics, {lesson_total} lessons"))

        q_created = 0
        for topic_slug, difficulty, text, choices, explanation in QUESTIONS:
            topic = topic_by_slug.get(topic_slug)
            if topic is None:
                self.stderr.write(f"Unknown topic slug in question bank: {topic_slug}")
                continue
            question, was_created = Question.objects.update_or_create(
                course=course,
                text=text,
                defaults={
                    "topic": topic,
                    "difficulty": difficulty,
                    "explanation": explanation,
                    "is_active": True,
                },
            )
            question.choices.all().delete()
            Choice.objects.bulk_create(
                [
                    Choice(question=question, text=c_text, is_correct=correct, order=i)
                    for i, (c_text, correct) in enumerate(choices)
                ]
            )
            if was_created:
                q_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Question bank: {len(QUESTIONS)} questions ({q_created} new) with choices."
            )
        )
        self.stdout.write(self.style.SUCCESS("AWS SAA course seeded successfully."))
