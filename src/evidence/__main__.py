"""Print the numerical evidence used in the two READMEs."""
import json

from .results import development, historical, load


def main():
    it = load("it")
    if it != load("en"):
        raise ValueError("The two language editions disagree")
    base, study, extra, _ = it
    result = {
        "historical": historical(base, study),
        "development": development(base, study, extra),
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
