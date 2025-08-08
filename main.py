from pack import Packer
import os

def group():
    packer = Packer()
    packer.initialize()
    packer.pack()

if __name__ == "__main__":
    group()

    # app = QCoreApplication([])
    # app.exec()