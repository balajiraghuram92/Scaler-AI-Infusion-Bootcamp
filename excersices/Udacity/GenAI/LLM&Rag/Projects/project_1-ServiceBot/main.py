from chat_history import get_message_history,append_message
from model_response import model_response, model_user_intent
from model_intent import get_system_message,user_intent


def main():
    print("*"*60)
    print("Customer Service Bot ready: ")
    print("Type 'Quit' or 'Exit' to stop.")

    while True:
        try:
            user_input = input("You :").strip()

            if not user_input:
                continue

            if user_input.lower().strip() in {'quit', 'exit'}:
                print("GoodBye!")
                break 

            history = get_message_history()
            if not history:
                _intent = user_intent(user_input, model_user_intent)
                _system_message = get_system_message(_intent)
                append_message(
                    {
                        "role" : "system",
                        "content" : _system_message
                    })
                 
            ai_message = model_response(user_input) 
            ai_response = { 
                "role" : "assistant",
                "content" : ai_message
                }
            append_message(ai_response)
            print(f"Bot : {ai_message}")

        except (KeyboardInterrupt, EOFError):
            print("GoodBye!")
            break
        except Exception as e:
            print(f"Something went wrong: {e}")            



if __name__ == "__main__":
    main()