"""Writes messages.schema.json, the whole contract in one file: python -m foss_launch.messages"""

from . import SCHEMA_FILE, schema_text

if __name__ == "__main__":
    SCHEMA_FILE.write_text(schema_text())
