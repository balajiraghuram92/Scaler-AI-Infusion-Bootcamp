from chat_history import get_message_history

def main():
    print("*"*60)
    print("Customer Service Bot ready: ")
    print("Type 'Quit' or 'Exit' to stop.")

    while True:
        try:
            user_input = input("You :").strip()

            if not user_input:
                continue

            if user_input.lower().strip() in {'Quit', 'Exit'}:
                print("GoodBye!")
                break 

            history = get_message_historyl



if __name__ == "__main__":
    main()