import os, boto3, sqlite3
from strands import Agent,tool
from strands.models.bedrock import BedrockModel
import threading, asyncio, time

DB_PATH = "inventory_demo.db"
model_id = "global.amazon.nova-2-lite-v1:0"
region = "ap-southeast-2"
T0 = time.time()

queries = {
    "query_1" : "Check stock for PROD-123 and PROD-789, set PROD-456 to 25 units, then confirm PROD-456's new level",
    "query_2" :  "Can we ship 100 units of PROD-123? Check all warehouses: east, west, and central."}

with sqlite3.connect(DB_PATH) as conn:
    conn.execute("DROP TABLE IF EXISTS inventory")
    conn.execute("CREATE TABLE inventory (id TEXT PRIMARY KEY, NAME text, quantity INTEGER, price REAL)")
    conn.executemany(
        "INSERT INTO inventory VALUES (?, ?, ?, ?)",
        [
            ("PROD-123", "Wireless Mouse", 15, 29.99),
            ("PROD-456", "USB-C Hub", 0, 49.99),
            ("PROD-789", "Mechanical Keyboard", 8, 89.99),
        ],
    )
print("Database ready:", DB_PATH)


CONNECTIONS_OPENED = 0

def connect_to_database():
    """Open a new database connection and count it."""
    global CONNECTIONS_OPENED
    CONNECTIONS_OPENED +=1
    return sqlite3.connect(DB_PATH, check_same_thread=False)

class InventoryTools:

    def __init__(self) -> None:
        self.db = connect_to_database()
        self.lock = threading.Lock()


    @tool
    def check_stock(self, product_id: str) -> str:
        """Check product stock
            Args:
                product_id : the specific product for which the product stock should be verified against
            Returns:
                return if the stock exist for the specified product or not.
        """
        with self.lock:
            row = self.db.execute("SELECT quantity FROM inventory WHERE id = ?", (product_id,)).fetchone()
        
        return f"{product_id}: {row[0]} units" if row else f"{product_id} not found"

    @tool
    def update_stock(self, product_id: str, quantity: int) -> str:
        """Update product stock
            Args:
                product_id : the specified product for which the product stock should be verified against
                quantity: how many quantity of the specified product we need to update to.
            Returns:
                    returns the updated quanity of the specified product.
        ."""
        
        with self.lock:
            self.db.execute("UPDATE inventory SET quantity = ? WHERE id = ?", (quantity, product_id))
            self.db.commit() 
        return f"Updated {product_id} to {quantity} units"

    @tool
    async def check_warehouse_inventory(self, product_id: str, warehouse: str) -> dict:
        """Check inventory at a specific warehouse.

            Args:
                product_id: Product ID to check
                warehouse: Warehouse identifier (e.g., "east", "west", "central")
            """
        print(f"[{time.time()-T0:5.2f}s] start {warehouse}")
        await asyncio.sleep(2)
        print(f"[{time.time()-T0:5.2f}s] end   {warehouse}")

        data = {
                "east": {"PROD-123": 45, "PROD-456": 12},
                "west": {"PROD-123": 30, "PROD-456": 0},
                "central": {"PROD-123": 60, "PROD-456": 25},
            }

        quantity = data.get(warehouse, {}).get(product_id, 0)
        return {"warehouse": warehouse, "product_id": product_id, "quantity": quantity}
         

    def close(self) -> None:
       with self.lock:
            self.db.close()

async def main():
    llm = BedrockModel(model_id=model_id, region_name=region)
    inventory = InventoryTools()
    try:
        agent = Agent(llm, tools=[inventory.check_warehouse_inventory])
        start = T0
        response = await agent.invoke_async(queries["query_2"])
        elapsed = time.time() - start
        print("\n\n" + response.message["content"][0]["text"])
        print(f"\nTotal time: {elapsed:.1f}s (three sequential checks alone would take ~6s)")
    finally:
        inventory.close()

if __name__ == "__main__":
    asyncio.run(main())