# -- Project information -----------------------------------------------------
project = "ROSCon DE 2027 Navigation Workshop"
author = "Philipp Schnattinger, Shreyas Manjunath"
release = "2027"
html_title = "ROSCon DE 2027 Navigation Workshop"

# -- General config ----------------------------------------------------------
extensions = [
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_design",
]

myst_enable_extensions = ["colon_fence"]

exclude_patterns = ["_build"]

# -- HTML theme --------------------------------------------------------------
html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]

# Copybutton: ignore prompts in code blocks
copybutton_prompt_text = r">>> |\$ "
copybutton_prompt_is_regexp = True
