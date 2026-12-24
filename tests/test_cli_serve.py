import pytest

from fairvision.cli import check_bind


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_this_machine_is_allowed(host):
    check_bind(host, unsafe=False)


def test_a_public_address_needs_the_unsafe_flag():
    with pytest.raises(SystemExit):
        check_bind("0.0.0.0", unsafe=False)
    check_bind("0.0.0.0", unsafe=True)
