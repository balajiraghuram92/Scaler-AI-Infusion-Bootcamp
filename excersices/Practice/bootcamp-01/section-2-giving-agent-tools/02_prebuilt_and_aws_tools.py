import os, csv, io, json, time, zipfile, boto3
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands_tools import calculator, file_write, http_request, use_aws

model_id = "global.amazon.nova-2-lite-v1:0"
region   = "ap-southeast-2"

os.environ["BYPASS_TOOL-CONSENT"] = "true"

queries = {
    "calculator1": "What's 42 raised to the power of 9?",
    "calculator2": "Solve the equation x^2 + 5x + 6 = 0",
    "calculator3": "What's the derivative of sin(x) * cos(x)?",
    "forecast_weather1" : """ Fetch the 7-day forecast from
                            https://api.open-meteo.com/v1/forecast?latitude=12.97&longitude=77.59&daily=temperature_2m_max,temperature_2m_min&timezone=Asia/Kolkata
                            extract the daily maximum temperatures for Bangalore,
                            calculate the average maximum temperature over the period,
                            and save a short summary to weather_summary.txt 
                            
                            IF the file weather_summary.txt exists THEN
                                PRINT the contents of weather_summary.txt
                            ELSE
                                PRINT a note: no summary yet, scroll up to see which tools the agent called
                        """,

    } 

system_prompt = "you help with data analysis tasks"

def invoke_inbuilttools(model : BedrockModel):    
    agent = Agent(model, tools=[calculator, file_write, http_request])
    agent(queries["forecast_weather1"]) 
    print("\n")

def invoke_awstools(model : BedrockModel):
    aws_agent = Agent(
    model=model,
    tools=[use_aws, calculator],
    system_prompt=f"You are an AWS assistant that helps manage cloud resources. Use region {region}.",
    )
    aws_agent("List all S3 buckets in my account")
    print("\n")

def invoke_notebook2_awstool(model : BedrockModel):
    session = boto3.Session(region_name=region)
    account_id = session.client("sts").get_caller_identity()["Account"]
    s3 = session.client("s3")
    dynamodb = session.client("dynamodb")
    iam = session.client("iam")
    lambda_client = session.client("lambda")

    import uuid

    suffix = uuid.uuid4().hex[:6]
    BUCKET = f"agent-tools-demo-{account_id}-{region}-{suffix}"
    TABLE = F"customers-{suffix}"
    FUNCTION = f"order-processor-{suffix}"
    ROLE_NAME = f"order-processor-demo-role-{suffix}"


    s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": region})

    rows = [
    ("month", "region", "revenue"),
    ("2024-01", "North", 120000), ("2024-02", "North", 135000), ("2024-03", "North", 142000),
    ("2024-01", "South", 98000), ("2024-02", "South", 104000), ("2024-03", "South", 111000),
    ]

    
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    s3.put_object(Bucket=BUCKET, Key="sales-2024.csv", Body=buf.getvalue().encode())
    print(f"S3 bucket ready: s3://{BUCKET}/sales-2024.csv")

    dynamodb.create_table(
    TableName=TABLE,
    KeySchema=[{"AttributeName": "customer_id", "KeyType": "HASH"}],
    AttributeDefinitions=[{"AttributeName": "customer_id", "AttributeType": "S"}],
    BillingMode="PAY_PER_REQUEST",
    )
    dynamodb.get_waiter("table_exists").wait(TableName=TABLE)
    dynamodb.put_item(
        TableName=TABLE,
        Item={"customer_id": {"S": "12345"}, "name": {"S": "Asha Rao"}, "email": {"S": "asha@example.com"}},
    )
    print(f"DynamoDB table ready: {TABLE}")

    trust = {
    "Version": "2012-10-17",
    "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}],
    }
    role_arn = iam.create_role(RoleName=ROLE_NAME, AssumeRolePolicyDocument=json.dumps(trust))["Role"]["Arn"]
    iam.attach_role_policy(RoleName=ROLE_NAME, PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    time.sleep(10)  # let IAM propagate

    
    import textwrap

    handler_code = textwrap.dedent('''\
        import json

        def handler(event, context):
            order_id = event.get("order_id", "unknown")
            return {"order_id": order_id, "status": "PROCESSED", "message": f"Order {order_id} processed successfully"}
    ''')
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as z:
        z.writestr("lambda_function.py", handler_code)

    lambda_client.create_function(
    FunctionName=FUNCTION,
    Runtime="python3.12",
    Role=role_arn,
    Handler="lambda_function.handler",
    Code={"ZipFile": zip_buf.getvalue()},
    Timeout=10,
    )
    lambda_client.get_waiter("function_active_v2").wait(FunctionName=FUNCTION)
    print(f"Lambda function ready: {FUNCTION}")

    aws_agent = Agent(
        model=model,
        tools=[use_aws, calculator],
        system_prompt=f"You are an AWS assistant that helps manage cloud resources. Use region {region}.",
        )
    aws_agent(
            f"Read the sales data from S3 bucket '{BUCKET}' key 'sales-2024.csv', "
    "calculate the total revenue, and save a short summary back to the same bucket as 'sales-summary.txt'"
    )

    aws_agent(
    f"Look up customer ID 12345 in the DynamoDB table '{TABLE}' and update their email to newemail@example.com. "
    "Then read the item back to confirm."
    )
    
    aws_agent(f"Invoke the Lambda function '{FUNCTION}' with the payload {{\"order_id\": \"67890\"}} and tell me the result")

    for obj in s3.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        s3.delete_object(Bucket=BUCKET, Key=obj["Key"])
    s3.delete_bucket(Bucket=BUCKET)
    print("Deleted bucket", BUCKET)

    dynamodb.delete_table(TableName=TABLE)
    print("Deleted table", TABLE)

    lambda_client.delete_function(FunctionName=FUNCTION)
    iam.detach_role_policy(RoleName=ROLE_NAME, PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    iam.delete_role(RoleName=ROLE_NAME)
    print("Deleted Lambda function and role")

def main():
    model = BedrockModel(model_id=model_id,region_name=region)
    invoke_notebook2_awstool(model)

if __name__ == "__main__":
    main()