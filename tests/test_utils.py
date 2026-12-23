from fissix import driver, pygram, pytree

from modernize.utils import add_future


def test_add_future_after_last_statement():
    root = driver.Driver(pygram.python_grammar, convert=pytree.convert).parse_string(
        "from __future__ import division\n"
    )
    # drop the ENDMARKER so every child of the root is a future import
    root.children[-1].remove()
    add_future(root, "print_function")
    assert str(root) == (
        "from __future__ import print_function\nfrom __future__ import division\n"
    )
