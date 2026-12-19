## Project Description

Assess warming contributions from EU temperature neutrality emissions scenarios.

## File Structure

Notebooks are numbered and require to be run in order to correctly produce results.
config file contains configurations and file paths shared across notebooks.

## Installation

We do all our environment management using
[poetry](https://python-poetry.org/). To get started, you will need to make
sure that poetry is installed
([instructions here](https://python-poetry.org/docs/#installing-with-the-official-installer),
we found that pipx and pip worked better to install on a Mac).

To create the virtual environment, run

```sh
# Tell poetry to put virtual environments in the project
poetry config virtualenvs.in-project true
poetry install --all-extras
poetry run pre-commit install
```

These steps are also captured in the `Makefile` so if you want a single
command, you can instead simply run `make virtual-enviroment`.

Having installed your virtual environment, you can now run commands in your
virtual environment using

```sh
poetry run <command>
```

For example, to run Python within the virtual environment, run

```sh
poetry run python
```
-
As another example, to run a notebook server, run

```sh
poetry run jupyter notebook
```

### Tools

In this repository, we use the following tools:

- git for version-control (for more on version control, see
  [general principles: version control](https://gitlab.com/znicholls/mullet-rse/-/blob/main/book/theory/version-control.md))
  - for these purposes, git is a great version-control system so we don't
    complicate things any further. For an introduction to Git, see
    [this introduction from Software Carpentry](http://swcarpentry.github.io/git-novice/).
- [Poetry](https://python-poetry.org/docs/) for environment management
  (for more on environment management, see
  [general principles: environment management](https://gitlab.com/znicholls/mullet-rse/-/blob/main/book/theory/environment-management.md))
  - there are lots of environment management systems. Poetry works and for
    simple projects like this there is no need to overcomplicate things
  - we track the `poetry.lock` file so that the environment is completely
    reproducible on other machines or by other people (e.g. if you want a
    colleague to take a look at what you've done)
- [pre-commit](https://pre-commit.com/) with some very basic settings to get some
  easy wins in terms of maintenance, specifically:
  - code formatting with [black](https://black.readthedocs.io/en/stable/)
  - basic file checks (removing unneeded whitespace, not committing large
    files etc.)
  - (for more thoughts on the usefulness of pre-commit, see
    [general principles: automation](https://gitlab.com/znicholls/mullet-rse/-/blob/main/book/general-principles/automation.md)
    track your notebooks using
    [jupytext](https://jupytext.readthedocs.io/en/latest/index.html)
    (for more thoughts on the usefulness of Jupytext, see
    [tips and tricks: Jupytext](https://gitlab.com/znicholls/mullet-rse/-/blob/main/book/tips-and-tricks/managing-notebooks-jupytext.md))
  - this avoids nasty merge conflicts and incomprehensible diffs
