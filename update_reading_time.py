import math
import re
from pathlib import Path
import frontmatter
import nbformat

WORDS_PER_MINUTE = 200
CONTENT_DIR = Path(".")  # Dossier racine de vos contenus

def count_words(text: str) -> int:
    # Retire les blocs de code et les balises HTML/MyST basiques
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)
    words = re.findall(r"\b\w+\b", text)
    return len(words)

def format_time(word_count: int) -> str:
    minutes = max(1, math.ceil(word_count / WORDS_PER_MINUTE))
    return f"{minutes} min"

def process_markdown(file_path: Path):
    post = frontmatter.load(file_path)
    reading_time = format_time(count_words(post.content))
    
    if post.metadata.get("reading_time") != reading_time:
        post.metadata["reading_time"] = reading_time
        with open(file_path, "wb") as f:
            frontmatter.dump(post, f)
        print(f"Mis à jour : {file_path} ({reading_time})")

def process_notebook(file_path: Path):
    nb = nbformat.read(file_path, as_version=4)
    if not nb.cells:
        return

    # Compte les mots uniquement dans les cellules Markdown
    md_text = "\n".join(c.source for c in nb.cells if c.cell_type == "markdown")
    reading_time = format_time(count_words(md_text))

    # Dans MyST, le frontmatter d'un notebook est souvent dans une cellule raw ou la 1ère cellule markdown
    first_cell = nb.cells[0]
    if first_cell.cell_type in ["raw", "markdown"] and first_cell.source.startswith("---"):
        post = frontmatter.loads(first_cell.source)
        if post.metadata.get("reading_time") != reading_time:
            post.metadata["reading_time"] = reading_time
            first_cell.source = frontmatter.dumps(post)
            nbformat.write(nb, file_path)
            print(f"Mis à jour : {file_path} ({reading_time})")

if __name__ == "__main__":
    # Ignore les dossiers cachés et de build
    ignore_dirs = {"_build", ".git", ".ipynb_checkpoints", "node_modules"}
    
    for path in CONTENT_DIR.rglob("*"):
        if any(part in ignore_dirs for part in path.parts):
            continue
        if path.suffix == ".md":
            process_markdown(path)
        elif path.suffix == ".ipynb":
            process_notebook(path)
