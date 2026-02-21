from .utils import helper_one, helper_two, combined_helper

def process_data(data):
    step1 = helper_one(data)
    step2 = helper_two(step1)
    return step2

def advanced_process(data):
    return combined_helper(process_data(data))
