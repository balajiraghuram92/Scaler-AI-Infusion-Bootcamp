#This script is for string the user, assistant message history

_message_history: list[dict[str, str]] = []

def append_message(message:dict[str, str]):
    _message_history.append(message)

def get_message_history()->list[dict[str, str]]:
    return _message_history
