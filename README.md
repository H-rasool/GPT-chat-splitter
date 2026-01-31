# ChatGPT Conversation Migration Tool

A Python utility for splitting ChatGPT export files (`conversations.json`) into individual conversation files. This tool processes the exported conversation data and generates separate files for each conversation in both JSON and Markdown formats.

## Overview

This project migrates ChatGPT conversation exports by:
- Parsing the large `conversations.json` export file
- Extracting individual conversations from the nested mapping structure
- Generating separate files for each conversation in JSON and/or Markdown format
- Preserving conversation metadata (titles, timestamps, messages)
- Organizing output files with date-prefixed filenames

## Features

- **Dual Format Export**: Generate conversations in both JSON (compact, machine-readable) and Markdown (human-readable) formats
- **Message Extraction**: Intelligently extracts and sorts messages from ChatGPT's DAG (Directed Acyclic Graph) structure
- **Timestamp Sorting**: Messages are sorted by creation time to reconstruct the conversation thread
- **Flexible Filtering**: Option to hide system messages and tool/runner messages
- **Safe Filenames**: Automatically sanitizes conversation titles for use as filenames
- **Date Prefixing**: Optional date prefixing for better file organization

## Project Structure

```
.
├── conversations.json          # Input file: ChatGPT export (large JSON file)
├── New folder/
│   └── migration.py            # Main migration script
├── out_split/                  # Output directory
│   ├── YYYY-MM-DD_Title.json  # Individual conversation JSON files
│   └── YYYY-MM-DD_Title.md    # Individual conversation Markdown files
└── README.md                   # This file
```

## Requirements

- Python 3.6+
- Standard library only (no external dependencies)

## Usage

### Basic Usage

```bash
python "New folder/migration.py" conversations.json --out out_split --format both
```

### Command-Line Arguments

- `export_json` (required): Path to the `conversations.json` export file
- `--out` (optional): Output directory (default: `exported_conversations`)
- `--format` (optional): Output format - `json`, `md`, or `both` (default: `both`)
- `--hide-system` (optional): Exclude system messages from output
- `--hide-tool` (optional): Exclude tool/runner messages from output
- `--prefix-date` (optional): Prefix filenames with conversation creation date

### Examples

**Export to JSON only:**
```bash
python "New folder/migration.py" conversations.json --out out_split --format json
```

**Export to Markdown only:**
```bash
python "New folder/migration.py" conversations.json --out out_split --format md
```

**Export with date prefixes and hide system messages:**
```bash
python "New folder/migration.py" conversations.json --out out_split --format both --prefix-date --hide-system
```

**Export with all filters:**
```bash
python "New folder/migration.py" conversations.json --out out_split --format both --hide-system --hide-tool
```

## Output Format

### JSON Format

Each conversation is saved as a compact JSON file with the following structure:

```json
{
  "title": "Conversation Title",
  "create_time": 1746194999.386314,
  "update_time": 1746202551.399882,
  "messages": [
    {
      "role": "user",
      "create_time": 1746194997.607,
      "text": "Message content..."
    },
    {
      "role": "assistant",
      "create_time": 1746195008.439196,
      "text": "Response content..."
    }
  ]
}
```

### Markdown Format

Each conversation is saved as a readable Markdown file with:
- Title header
- Creation and update dates
- Messages formatted with role labels and timestamps
- Separators between messages

Example:
```markdown
# Conversation Title

*Created:* 2025-05-02
*Updated:* 2025-05-02

**USER** · 2025-05-02

Message content...

---

**ASSISTANT** · 2025-05-02

Response content...

---
```

## How It Works

1. **Input Parsing**: Reads the `conversations.json` file which contains a list of conversation objects
2. **Message Extraction**: For each conversation, extracts messages from the `mapping` structure (a DAG of message nodes)
3. **Message Sorting**: Sorts messages by `create_time` timestamp to reconstruct the conversation thread
4. **Content Normalization**: Handles different content formats:
   - Text content with parts array
   - Code content
   - Legacy string formats
5. **File Generation**: Creates sanitized filenames from conversation titles and writes output files

## Filename Generation

Filenames are generated from conversation titles with:
- Special characters replaced with underscores
- Path separators (`/`, `\`) replaced with hyphens
- Whitespace normalized
- Maximum length of 120 characters
- Optional date prefix (YYYY-MM-DD format)
- Untitled conversations default to "Untitled"

## Notes

- The tool flattens the conversation's message graph by sorting messages by `create_time`, which is a robust way to reconstruct the main thread for typical exports
- System and tool messages are included by default but can be filtered with `--hide-system` and `--hide-tool` flags
- Empty conversations are skipped during processing
- The script handles various content formats found in ChatGPT exports

## License

This project appears to be a utility script for personal use. Check with the original author for licensing information.

## Contributing

This is a utility script for processing ChatGPT exports. If you find bugs or have suggestions for improvements, feel free to submit issues or pull requests.
