"""Deployment settings."""

DEFAULT_FORMAT = "csv"

# formats a caller may request through api.export / api.output_name
ALLOWED_FORMATS = ("csv", "kv", "rack")

# suffix of the files written for each format
FILE_SUFFIX = {
    "csv": ".csv",
    "kv": ".txt",
    "rack": ".rac",
}
