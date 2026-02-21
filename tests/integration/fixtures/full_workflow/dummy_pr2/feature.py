from .core import process_data, advanced_process

def feature_logic(val):
    if val > 5:
        return advanced_process(val)
    return process_data(val)
