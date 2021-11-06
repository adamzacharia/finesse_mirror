"""Methods for saving outputs to files.

Currently just uses pickles until HDF is working.
"""
import pickle


def save(obj, filename):

    pickle.dump(obj, open(filename, "wb"))


def load(filename):
    return pickle.load(open(filename, "rb"))
