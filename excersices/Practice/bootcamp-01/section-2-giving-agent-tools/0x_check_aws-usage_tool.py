import os, json, datetime as dt
from concurrent.futures import ThreadPoolExecutor

import boto3
from botocore.exceptions import ClientError
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands_tools import calculator

MODEL_ID = "global.amazon.nova-2-lite-v1:0"
REGION = "ap-southeast-2"

os.environ["BYPASS_TOOL_CONSENT"] = "true"


# ---------- Tool 1: what did it cost? (Cost Explorer) ----------
@tool
def cost_by_service(days: int = 30) -> str:
    """Return AWS spend per service for the last `days` days, highest first (USD)."""
    ce = boto3.client("ce", region_name="us-east-1")  # CE only lives in us-east-1
    end = dt.date.today()
    start = end - dt.timedelta(days=days)
    totals, token = {}, None
    try:
        while True:
            kwargs = dict(
                TimePeriod={"Start": start.isoformat(), "End": end.isoformat()},
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
            )
            if token:
                kwargs["NextPageToken"] = token
            resp = ce.get_cost_and_usage(**kwargs)
            for period in resp["ResultsByTime"]:
                for g in period["Groups"]:
                    svc = g["Keys"][0]
                    totals[svc] = totals.get(svc, 0.0) + float(g["Metrics"]["UnblendedCost"]["Amount"])
            token = resp.get("NextPageToken")
            if not token:
                break
    except ClientError as e:
        return json.dumps({"error": e.response["Error"]["Code"], "message": e.response["Error"]["Message"]})

    rows = [{"service": s, "cost_usd": round(c, 4)} for s, c in totals.items() if abs(c) >= 0.0001]
    rows.sort(key=lambda r: r["cost_usd"], reverse=True)
    return json.dumps({
        "period": f"{start} to {end}",
        "total_usd": round(sum(r["cost_usd"] for r in rows), 2),
        "by_service": rows,
    })


# ---------- Tool 2: what is still running / billing? (per-region scan) ----------
def _scan_region(region: str) -> list[dict]:
    found = []
    s = boto3.Session(region_name=region)

    def add(service, rid, state, note):
        found.append({"service": service, "region": region, "id": rid, "state": state, "note": note})

    def safe(fn):
        try:
            fn()
        except ClientError as e:
            add("SCAN-ERROR", fn.__name__, "skipped", e.response["Error"]["Code"])

    def ec2_instances():
        ec2 = s.client("ec2")
        for page in ec2.get_paginator("describe_instances").paginate():
            for r in page["Reservations"]:
                for i in r["Instances"]:
                    st = i["State"]["Name"]
                    if st == "terminated":
                        continue
                    note = {"running": "BILLING compute + EBS",
                            "stopped": "no compute charge, but EBS volumes still bill"}.get(st, st)
                    add("EC2 instance", i["InstanceId"], st, f'{i["InstanceType"]}; {note}')

    def ebs():
        ec2 = s.client("ec2")
        for page in ec2.get_paginator("describe_volumes").paginate():
            for v in page["Volumes"]:
                if v["State"] == "available":  # unattached
                    add("EBS volume", v["VolumeId"], "unattached", f'{v["Size"]} GiB, BILLING for nothing')
        for a in ec2.describe_addresses()["Addresses"]:
            if "AssociationId" not in a:
                add("Elastic IP", a.get("PublicIp"), "unassociated", "BILLING for nothing")
        for n in ec2.describe_nat_gateways(Filter=[{"Name": "state", "Values": ["available"]}])["NatGateways"]:
            add("NAT Gateway", n["NatGatewayId"], "available", "BILLING hourly + data")

    def rds():
        for d in s.client("rds").describe_db_instances()["DBInstances"]:
            st = d["DBInstanceStatus"]
            add("RDS instance", d["DBInstanceIdentifier"], st,
                f'{d["DBInstanceClass"]}; ' + ("BILLING" if st == "available" else "storage still bills"))

    def elb():
        for lb in s.client("elbv2").describe_load_balancers()["LoadBalancers"]:
            add("Load balancer", lb["LoadBalancerName"], lb["State"]["Code"], f'{lb["Type"]}; BILLING hourly')

    def eks():
        for name in s.client("eks").list_clusters()["clusters"]:
            add("EKS cluster", name, "active", "BILLING ~$0.10/hr + nodes")

    def dynamo():
        d = s.client("dynamodb")
        for t in d.list_tables()["TableNames"]:
            desc = d.describe_table(TableName=t)["Table"]
            mode = desc.get("BillingModeSummary", {}).get("BillingMode", "PROVISIONED")
            add("DynamoDB table", t, desc["TableStatus"], f"{mode}; storage bills, provisioned also bills capacity")

    def lambdas():
        n = len(s.client("lambda").list_functions()["Functions"])
        if n:
            add("Lambda", f"{n} functions", "n/a", "pay per invocation only, no idle cost")

    for fn in (ec2_instances, ebs, rds, elb, eks, dynamo, lambdas):
        safe(fn)
    return found


@tool
def scan_billable_resources(regions: str = "") -> str:
    """Scan AWS regions for resources that incur charges and report their state.
    `regions` is a comma-separated list; empty means every enabled region."""
    base = boto3.Session(region_name=REGION)
    if regions.strip():
        region_list = [r.strip() for r in regions.split(",")]
    else:
        region_list = [r["RegionName"] for r in base.client("ec2").describe_regions()["Regions"]]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = [item for sub in pool.map(_scan_region, region_list) for item in sub]

    # S3 is global
    try:
        for b in base.client("s3").list_buckets()["Buckets"]:
            results.append({"service": "S3 bucket", "region": "global", "id": b["Name"],
                            "state": "exists", "note": "storage bills per GB"})
    except ClientError as e:
        results.append({"service": "SCAN-ERROR", "region": "global", "id": "s3_list_buckets",
                        "state": "skipped", "note": e.response["Error"]["Code"]})

    return json.dumps({"regions_scanned": len(region_list), "resources": results})


# ---------- Agent ----------
SYSTEM = """You are an AWS cost auditor. You are READ-ONLY: never stop, delete or modify anything.
1. Call cost_by_service for the spend.
2. Call scan_billable_resources for what exists.
3. Report: (a) total spend and top services, (b) a table of resources still active/billing,
(c) resources that are stopped but still cost money (EBS, RDS storage), (d) stopped/terminated resources
that are no longer costing compute, (e) recommended cleanups, clearly labelled as suggestions.
If any result contains an error or a SCAN-ERROR row, list it under 'Could not check' with the
missing permission instead of treating it as 'nothing found'."""


def main():
    model = BedrockModel(model_id=MODEL_ID, region_name=REGION)
    agent = Agent(
        model=model,
        tools=[cost_by_service, scan_billable_resources, calculator],
        system_prompt=SYSTEM,
    )
    agent("Audit my AWS account: what did the last 30 days cost per service, "
          "and which resources are still active and costing me?")


if __name__ == "__main__":
    main()