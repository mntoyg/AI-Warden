import unittest

from drill_fake_dns import parse_bind_address


class FakeDnsBindAddressTests(unittest.TestCase):
    def test_accepts_specific_ipv4_addresses(self) -> None:
        for address in ("127.0.0.1", "172.19.0.4"):
            with self.subTest(address=address):
                self.assertEqual(parse_bind_address(address), address)

    def test_rejects_unspecified_address(self) -> None:
        with self.assertRaises(ValueError):
            parse_bind_address("0.0.0.0")

    def test_rejects_non_ipv4_and_malformed_addresses(self) -> None:
        for address in ("::1", "not-an-ip", "", None):
            with self.subTest(address=address):
                with self.assertRaises(ValueError):
                    parse_bind_address(address)


if __name__ == "__main__":
    unittest.main()
