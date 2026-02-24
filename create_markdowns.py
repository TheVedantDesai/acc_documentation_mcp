import os
import glob

from bs4 import BeautifulSoup
from markdownify import markdownify as md
from tqdm import tqdm


def clean_autodesk_docs(input_folder, output_folder):
    # Create output directory for clean Markdown files
    os.makedirs(output_folder, exist_ok=True)

    # Grab all HTML/HTM files from the extracted CHM folder
    html_files = glob.glob(os.path.join(input_folder, "**", "*.htm*"), recursive=True)
    total = len(html_files)
    print(f"Found {total} files to process. Starting cleanup...")

    seen_filenames = {}  # track duplicates to avoid silent overwrites
    written = skipped = failed = 0

    # Two stacked bars: line 1 = current filename, line 2 = overall progress
    file_label = tqdm(bar_format="{desc}", position=0, leave=True)
    bar = tqdm(total=total, unit="file", dynamic_ncols=True, colour="green", position=1, leave=True)

    try:
        for file_path in html_files:
            file_label.set_description(f"File: {os.path.basename(file_path)}")
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    soup = BeautifulSoup(f, "html.parser")

                # Autodesk API docs isolate content in a div with id="mainSection"
                main_content = soup.find("div", id="mainSection")

                # Fallback to the full body if the specific div is not found
                if not main_content:
                    main_content = soup.find("body")

                # Skip files with no usable content
                if not main_content:
                    skipped += 1
                    continue

                # Strip elements that add noise for LLMs
                for tag in main_content(["script", "style", "nav", "footer", "iframe"]):
                    tag.decompose()

                # Derive a title for the Markdown header
                title_tag = soup.find("title")
                title = (
                    title_tag.text.strip()
                    if title_tag
                    else os.path.splitext(os.path.basename(file_path))[0]
                )

                # Convert cleaned HTML to Markdown
                markdown_text = md(str(main_content), heading_style="ATX")

                # Build a safe filename from the title
                safe_filename = "".join(
                    c for c in title if c.isalpha() or c.isdigit() or c in (" ", "-", "_")
                ).strip()

                # Fall back to the original filename stem if title yielded nothing
                if not safe_filename:
                    safe_filename = os.path.splitext(os.path.basename(file_path))[0]

                # Deduplicate: append a counter when the same name appears more than once
                if safe_filename in seen_filenames:
                    seen_filenames[safe_filename] += 1
                    safe_filename = f"{safe_filename}_{seen_filenames[safe_filename]}"
                else:
                    seen_filenames[safe_filename] = 0

                output_path = os.path.join(output_folder, f"{safe_filename}.md")

                with open(output_path, "w", encoding="utf-8") as out_f:
                    out_f.write(f"# {title}\n\n{markdown_text}")
                written += 1

            except Exception as e:
                tqdm.write(f"  [ERROR] {os.path.basename(file_path)}: {e}")
                failed += 1

            finally:
                bar.update(1)

    finally:
        file_label.close()
        bar.close()

    print(f"\nDone. {written} written | {skipped} skipped (no content) | {failed} failed")


if __name__ == "__main__":
    # chm_docs/ is the extracted CHM folder at the workspace root
    INPUT_DIR  = os.path.join(os.path.dirname(__file__), "..", "chm_docs")
    OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "_autodesk_docs")

    clean_autodesk_docs(INPUT_DIR, OUTPUT_DIR)
