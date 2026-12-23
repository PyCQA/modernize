from fissix import driver, pygram, pytree
from fissix.fixer_util import Name
from utils import check_on_input

from modernize.fixes.fix_urllib_six import FixUrllibSix

URLLIB_MODULE_REFERENCE = (
    """\
import urllib
urllib.quote_plus('hello world')
""",
    """\
from __future__ import absolute_import
import six.moves.urllib.request, six.moves.urllib.parse, six.moves.urllib.error
six.moves.urllib.parse.quote_plus('hello world')
""",
)


URLLIB_FUNCTION_REFERENCE = (
    """\
from urllib2 import urlopen
urlopen('https://www.python.org')
""",
    """\
from __future__ import absolute_import
from six.moves.urllib.request import urlopen
urlopen('https://www.python.org')
""",
)


URLLIB_MULTI_IMPORT_REFERENCE = (
    """\
from urllib2 import HTTPError, urlopen
""",
    """\
from __future__ import absolute_import
from six.moves.urllib.error import HTTPError
from six.moves.urllib.request import urlopen
""",
)


URLLIB_IMPORT_AS = (
    """\
from urllib2 import urlopen as urlo
from urllib2 import HTTPError, URLError as urle
""",
    """\
from __future__ import absolute_import
from six.moves.urllib.request import urlopen as urlo
from six.moves.urllib.error import HTTPError, URLError as urle
""",
)


# Can't be converted; translation would emit a warning.
URLIB_INVALID_CODE = (
    """\
from urllib2 import *
from urllib2 import foobarraz
from urllib2 import foo, bar as raz
import urllib as urllib_py2
import urllib
urllib.foobarraz('hello world')
""",
    """\
from __future__ import absolute_import
from urllib2 import *
from urllib2 import foobarraz
from urllib2 import foo, bar as raz
import urllib as urllib_py2
import six.moves.urllib.request, six.moves.urllib.parse, six.moves.urllib.error
urllib.foobarraz('hello world')
""",
)


def test_urllib_module_reference():
    check_on_input(*URLLIB_MODULE_REFERENCE)


def test_urllib_function_reference():
    check_on_input(*URLLIB_FUNCTION_REFERENCE)


def test_urllib_multi_import():
    check_on_input(*URLLIB_MULTI_IMPORT_REFERENCE)


def test_urllib_import_as():
    check_on_input(*URLLIB_IMPORT_AS)


def test_urllib_invalid_imports():
    check_on_input(*URLIB_INVALID_CODE)


URLLIB_MULTI_IMPORT_INDENTED = (
    """\
if x:
    from urllib2 import HTTPError, urlopen
""",
    """\
from __future__ import absolute_import
if x:
    from six.moves.urllib.error import HTTPError
    from six.moves.urllib.request import urlopen
""",
)


def test_urllib_multi_import_indented():
    check_on_input(*URLLIB_MULTI_IMPORT_INDENTED)


URLLIB_SINGLE_ERROR_IMPORT = (
    """\
from urllib2 import HTTPError
""",
    """\
from __future__ import absolute_import
from six.moves.urllib.error import HTTPError
""",
)


def test_urllib_single_error_import():
    check_on_input(*URLLIB_SINGLE_ERROR_IMPORT)


def _fixer_and_node():
    tree = driver.Driver(pygram.python_grammar, convert=pytree.convert).parse_string(
        "x\n"
    )
    log = []
    fixer = FixUrllibSix({"print_function": False}, log)
    fixer.start_tree(tree, "input.py")
    return fixer, tree.children[0], log


def test_transform_member_invalid_member():
    fixer, node, log = _fixer_and_node()
    fixer.transform_member(
        node, {"mod_member": Name("urllib2"), "member": Name("bogus")}
    )
    assert "This is an invalid module element" in log


def test_transform_dot_invalid_member():
    fixer, node, log = _fixer_and_node()
    fixer.transform_dot(
        node, {"bare_with_attr": Name("urllib2"), "member": Name("bogus")}
    )
    assert "This is an invalid module element" in log


def test_transform_no_results():
    fixer, node, log = _fixer_and_node()
    fixer.transform(node, {})
    assert log == []
