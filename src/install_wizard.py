import os
import sys

# Ensure the parent directory is in the path to import from 'scripts'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.create_markdowns import clean_autodesk_docs
from scripts.create_vector_db import build_vector_db

def prompt_yes_no(question: str) -> bool:
    """Ask a yes/no question via input() and return their answer."""
    valid = {"yes": True, "y": True, "ye": True, "no": False, "n": False}
    prompt = f"{question} [y/N]: "
    while True:
        sys.stdout.write(prompt)
        choice = input().lower().strip()
        if choice == '':
            return False
        elif choice in valid:
            return valid[choice]
        else:
            sys.stdout.write("Please respond with 'yes' or 'no' (or 'y' or 'n').\n")

def main():
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    
    VECTOR_DB_DIR = os.path.join(_SCRIPT_DIR, '..', 'data', 'autodesk_vectordb')
    MD_DOCS_DIR   = os.path.join(_SCRIPT_DIR, '..', 'data', '_autodesk_docs')
    CHM_DOCS_DIR  = os.path.join(_SCRIPT_DIR, '..', 'data', 'chm_docs')

    print("=============================================")
    print("  Autodesk Docs MCP Server — Data Pipeline")
    print("=============================================")
    print()

    # 1. Check Vector DB
    if os.path.exists(VECTOR_DB_DIR) and os.path.exists(os.path.join(VECTOR_DB_DIR, "chroma.sqlite3")):
        print(f"✅ Vector database found at: {os.path.abspath(VECTOR_DB_DIR)}")
        print("Everything is ready! You can run the server with: python server.py")
        return

    print(f"❌ Vector database NOT found at: {os.path.abspath(VECTOR_DB_DIR)}")
    if not prompt_yes_no("Do you want to build the vector database now?"):
        print("Exiting.")
        return

    # 2. Vector DB missing — check for Markdown docs
    print("\n--- Checking for Markdown documents ---")
    if os.path.exists(MD_DOCS_DIR) and any(f.endswith('.md') for f in os.listdir(MD_DOCS_DIR)):
        print(f"✅ Markdown documents found in: {os.path.abspath(MD_DOCS_DIR)}")
        print("Building vector database...")
        build_vector_db(MD_DOCS_DIR, VECTOR_DB_DIR)
        print("\n✅ Setup complete! You can now run the server with: python server.py")
        return

    print(f"❌ Markdown documents NOT found in: {os.path.abspath(MD_DOCS_DIR)}")
    if not prompt_yes_no("Do you want to generate Markdown docs from CHM HTML files?"):
        print("Exiting.")
        return

    # 3. Markdown docs missing — check for CHM raw HTML
    print("\n--- Checking for raw CHM HTML files ---")
    if os.path.exists(CHM_DOCS_DIR) and any(f.endswith(('.htm', '.html')) for root, _, files in os.walk(CHM_DOCS_DIR) for f in files):
        print(f"✅ Raw CHM files found in: {os.path.abspath(CHM_DOCS_DIR)}")
        print("Step 1/2: Generating Markdown documents...")
        clean_autodesk_docs(CHM_DOCS_DIR, MD_DOCS_DIR)
        
        print("\nStep 2/2: Building vector database...")
        build_vector_db(MD_DOCS_DIR, VECTOR_DB_DIR)
        print("\n✅ Setup complete! You can now run the server with: python server.py")
        return
        
    print(f"❌ Raw CHM files NOT found in: {os.path.abspath(CHM_DOCS_DIR)}")
    print("   Please place your extracted Autodesk CHM HTML files into the 'chm_docs' folder and run this script again.")
    sys.exit(1)

if __name__ == "__main__":
    main()
