import requests, os
from strands import Agent, tool
from strands.models.bedrock import BedrockModel  
 
queries = {
    "check_server":"Is the staging server running? check https://httpbin.org/get",
    "pull_salesdata": "Pull last quarter's sales data and email a summary to team@company.com",
    "tip_calculator1": "The bill is $85. What's a 20% tip, and how much does each person pay if we're splitting it 4 ways?",
    "tip_calculator2":"What's a 15% tip on $42?",
    "tip_calculator3":"Bill is $120, we want to tip 18%, split between 3 people",
    "tip_calculator4":"Calculate tip for $67.50 at 20%",
    "inventory1" : "Is PROD-123 in stock?",
    "inventory2" : "Do we have PROD-456 available?",
    "inventory3" : "Check inventory for PROD-789",
    "inventory4" : "Can I order PROD-123 right now?"
    }

model_id = "global.amazon.nova-2-lite-v1:0"
region = "ap-southeast-2"

@tool
def check_server_status_plain(server_url:str) -> str:
    """ check if a server is responding by making an HTTP request.
    
        Args: 
            server_url: The URL of the server to check

        Returns:
            A message indicating whether the server is up or down with status_code if up
    """

    try:
        response = requests.get(server_url, timeout=5)
        return f"Server is up. Staus code: {response.status_code}"
    except :
        return f"Server is down or unreachable."

@tool
def get_sales_data(quarter:str) -> dict:
    """ Retrieve Sale data for a specific quarter. 
    Args:
        quarter: the specific quarter to get the sales data

    Returns: A Sale data for the provided quarter
    """
    return {"revenue": 1250000, "deals": 47, "quarter": quarter}

@tool
def analyze_sales(revenue : int, deals : int, quarter: str)-> str:
    """ Calculate key metrics from sales data. 
        Args:
            revenue : the revenue extracted from the sales data for a spefic quarter
            deals: how many deals were closed for a specific quarter
            quarter : the specific quarter for both the revenue or deals
        Returns:
            a string which has details on the revenue, no of deals, average deals for the specified quarter
    """
    avg_deal = revenue/deals
    return f"{quarter} : ${revenue:,} revenue, {deals} deals, ${avg_deal:,.0f} avg deal size"

@tool
def send_emails(to:str, subject:str, body : str) -> str:
    """
        Send an email message
        Args:
            to : to address which is required for the email or to whom the email is send.
            subject: the subject of the email
            body: the body of the email
        Return:
            A string confirming the response Email was sent to the specified address
    """
    print(f"\n [EMAIL] to = {to} | subject={subject}\n{body}\n")
    return f"Email was send to {to}"


@tool
def calculate_tip(bill_amount : float, tip_percentage: float, num_people: int = 1) -> dict:
    """
        Calculate tip and split the bill amoung people

        Args:
            bill_amount : Total bill amount in dollars
            tip_percentage: Tip perccentage (e.g., 15, 18, 20)
            num_people : Number of people splitting the bill (default : 1)
    """

    tip = bill_amount * (tip_percentage / 100)
    total = bill_amount + tip
    per_person = total / num_people

    return {
        "bill" : bill_amount,
        "tip" : round(tip, 2),
        "total" : round(total, 2),
        "per_person" : round(per_person, 2)
    }


@tool
def check_inventory(product_id:str) -> str:
    """Check if a product is in stock.

    Args:
        product_id: The product ID to check (e.g., "PROD-123")
    """
    inventory = {"PROD-123":15 , "PROD-456": 0, "PROD-789": 8}
    quantity = inventory.get(product_id, 0)

    if quantity > 0:
         return f"Product {product_id} is in stock. We have {quantity} units available."
    return f"Product {product_id} is currently out of stock."




def main():
    model = BedrockModel(model_id=model_id,region_name=region)
    agent = Agent(model, tools=[check_inventory, calculate_tip,check_server_status_plain, get_sales_data, analyze_sales,send_emails])
    agent(queries["inventory1"]) 
    agent(queries["inventory2"]) 
    agent(queries["inventory3"]) 
    agent(queries["inventory4"]) 
    print("\n")


if __name__ == "__main__":
    main()