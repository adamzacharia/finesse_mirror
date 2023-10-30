import configparser

# to be used in the docker ci
if __name__ == "__main__":
    conf = configparser.ConfigParser()
    conf.read("../pyproject.toml")
    requirements = conf["build-system"]["requires"]
    requirements = requirements.replace("[", "").replace("]", "")
    requirements = requirements.split('"')
    requirements = [item for item in requirements if len(item) > 2]
    requirements = " ".join(f"'{item}'" for item in requirements if len(item) > 2)
    print(requirements)
