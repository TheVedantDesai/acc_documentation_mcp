import os
from create_markdowns import clean_autodesk_docs

def main():
    # chm_docs/ is the extracted CHM folder at the workspace root
    INPUT_DIR  = os.path.join(os.path.dirname(__file__), '..', 'chm_docs')
    OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', '_autodesk_docs')

    clean_autodesk_docs(INPUT_DIR, OUTPUT_DIR)
    print("Done! Drop the _autodesk_docs folder into your VS Code workspace.")


if __name__ == "__main__":
    main()
