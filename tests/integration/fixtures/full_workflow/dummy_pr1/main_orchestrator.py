from module_b import use_new_method
from module_c import another_use
from module_d import combined_use

def orchestrate():
    use_new_method()
    another_use()
    combined_use()

if __name__ == "__main__":
    orchestrate()
