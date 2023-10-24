import configparser

# to be used in the docker ci
if __name__ == "__main__":
    conf = configparser.ConfigParser()
    conf.read("pyproject.toml")
    requirements = conf["build-system"]["requires"]
    requirements = requirements.replace("[", "").replace("]", "")
    requirements = requirements.split('"')
    requirements = [item for item in requirements if len(item) > 2]
    for requirement in requirements:
        if len(requirement) > 2:
            print(requirement, "\n")
