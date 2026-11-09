MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
REGION = "ap-southeast-2"


import os
from strands import Agent
from strands.multiagent import GraphBuilder
from strands.models.bedrock import BedrockModel

model = BedrockModel(model_id=MODEL_ID, region_name=REGION)


risk_analyzer = Agent(
    name="risk_analyzer",
    model=model,
    callback_handler=None,
    system_prompt="""Analyze the order's risk level and pick exactly ONE category:
            - HIGH_VALUE: orders over $1,000
            - SUSPICIOUS: mismatched billing/shipping country, brand-new account with a large order, or known fraud patterns
            - LOW_RISK: regular orders from trusted customers
            If more than one applies, SUSPICIOUS wins over HIGH_VALUE.
            Give a one-paragraph explanation, then finish with a final line in exactly this format:
            RISK_CATEGORY: <HIGH_VALUE|SUSPICIOUS|LOW_RISK>""",
)


manual_review_agent = Agent(
    name= "manual_review_agent",
    model=model,
    callback_handler=None,
    system_prompt="Review high-value orders. Verify customer identity, check order history, and approve or flag for further review.",
)


fraud_detection_agent = Agent(
    name="fraud_dection_agent",
    model=model,
    callback_handler=None,
    system_prompt="Run fraud detection on suspicious orders: known fraud patterns, velocity checks, and device fingerprinting. Decide whether to proceed.",
)

inventory_agent = Agent(
    name="inventory_agent",
    model=model,
    callback_handler=None,
    system_prompt="""Check inventory for the order items. Assume laptops, books and phones are in stock and
anything described as 'limited edition' or 'pre-order' is out of stock.
Explain briefly, then finish with a final line in exactly this format:
STOCK_STATUS: <IN_STOCK|OUT_OF_STOCK>""",
)

shipping_agent = Agent(
    name="shipping_agent",
    model=model,
    callback_handler=None,
    system_prompt="Generate a shipping label and process the shipment. Confirm a tracking number and estimated delivery date.",
)

refund_agent = Agent(
    name="refund_agent",
    model=model,
    callback_handler=None,
    system_prompt="Process a refund for out-of-stock items. Notify the customer and initiate the payment reversal.",
)

print("All Agents created.")

import re

def decision(state, node_id: str, label:str) -> str:
    """ Return the value of the final 'LABEL: VALUE' line written by a node. """
    text = str(state.results.get(node_id, ""))
    matches = re.findall(rf"{label}\s*:\s*([A-Z_]+)", text.upper())
    return matches[-1] if matches else ""

def is_high_value(state):
    return decision(state, "risk_analyzer", "RISK_CATEGORY") == "HIGH_VALUE"

def is_suspicios(state):
    return decision(state, "risk_analyzer", "RISK_CATEGORY") == "SUSPICIOUS"

def is_low_risk(state):
    return decision(state, "risk_analyzer", "RISK_CATEGORY") == "LOW_RISK"


def is_in_stock(state):
    return decision(state, "inventory_agent", "STOCK_STATUS") == "IN_STOCK"


def is_out_of_stock(state):
    return decision(state, "inventory_agent", "STOCK_STATUS") == "OUT_OF_STOCK"


print("✓ Routing conditions defined")



builder = GraphBuilder()

#Nodes
builder.add_node(risk_analyzer, "risk_analyzer")
builder.add_node(manual_review_agent, "manual_review_agent")
builder.add_node(fraud_detection_agent, "fraud_detection_agent")
builder.add_node(inventory_agent, "inventory_agent")
builder.add_node(shipping_agent, "shipping_agent")
builder.add_node(refund_agent, "refund_agent")

#edges
builder.add_edge("risk_analyzer", "manual_review_agent", condition=is_high_value)
builder.add_edge("risk_analyzer", "fraud_detection_agent", condition=is_suspicios)
builder.add_edge("risk_analyzer", "inventory_agent", condition=is_low_risk)

builder.add_edge("manual_review_agent", "inventory_agent")
builder.add_edge("fraud_detection_agent","inventory_agent")

builder.add_edge("inventory_agent", "shipping_agent", is_in_stock)
builder.add_edge("inventory_agent", "refund_agent", is_out_of_stock)

builder.set_entry_point("risk_analyzer")
graph = builder.build()

print("Graph built")


def show_path(result):
    path = " → ".join(node.node_id for node in result.execution_order)
    print(f"Status: {result.status}\nPath:   {path}")
    last = result.execution_order[-1].node_id
    print(f"\nFinal step ({last}):\n{result.results[last].result}")

queries = ["Order #12345: $1,500 laptop from an existing customer with 3 previous orders; billing and shipping address match",
           "Order #67890: $45 book from a returning customer with 50+ previous orders",
            ("Order #11111: $800 limited edition headphones, account created 5 minutes ago, "
            "shipping to a different country than the billing address"),
]

for q in queries:
    result = graph(q)
    show_path(result)
    print("&" * 90)