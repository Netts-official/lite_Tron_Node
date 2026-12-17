from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import resource_fees as fees
else:
    import resource_fees as fees


FIXTURE = Path(__file__).with_name("chain_parameters.json")


class ResourceFeesTests(unittest.TestCase):
    def test_parameters_by_key_and_omitted_zero(self):
        data = {"chainParameter": [
            {"key": "unrelated"},
            {"key": "getTransactionFee"},
            {"key": "getEnergyFee", "value": "123"},
        ]}
        self.assertEqual(fees.rates(data), (123, 0))

    def test_missing_parameter_has_no_fallback_price(self):
        with self.assertRaisesRegex(ValueError, "missing chain parameter: getEnergyFee"):
            fees.rates({"chainParameter": [{"key": "getTransactionFee", "value": 1000}]})

    def test_invalid_rate(self):
        for value in (-1, False, 1.5, "NaN", None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid rate"):
                fees.rates({"chainParameter": [{"key": "getEnergyFee", "value": value}]})

    @patch.object(fees, "HTTPConnection")
    def test_local_get(self, connection):
        response = BytesIO(FIXTURE.read_bytes())
        response.status = 200
        node = connection.return_value
        node.getresponse.return_value = response
        self.assertEqual(fees.rates(fees.read_parameters(None)), (100, 1000))
        connection.assert_called_once_with("127.0.0.1", 8090, timeout=5)
        node.request.assert_called_once_with("GET", "/wallet/getchainparameters")
        node.close.assert_called_once()

    @patch.object(fees, "HTTPConnection")
    def test_http_error(self, connection):
        node = connection.return_value
        node.getresponse.return_value.status = 503
        with self.assertRaisesRegex(ValueError, "HTTP 503"):
            fees.read_parameters(None)
        node.close.assert_called_once()

    @patch.object(fees, "HTTPConnection")
    def test_network_error(self, connection):
        node = connection.return_value
        node.request.side_effect = TimeoutError("timed out")
        error = StringIO()
        with patch.object(sys, "argv", ["resource_fees.py"]), redirect_stderr(error):
            with self.assertRaises(SystemExit) as exit_status:
                fees.main()
        self.assertEqual(exit_status.exception.code, 2)
        self.assertIn("timed out", error.getvalue())
        node.close.assert_called_once()

    @patch.object(fees, "HTTPConnection")
    def test_offline_amounts(self, connection):
        for deficit, trx in [("65000", "6.500000"), ("1", "0.000100"), ("0", "0.000000")]:
            args = ["resource_fees.py", "--file", str(FIXTURE), "--energy-deficit", deficit]
            output = StringIO()
            with self.subTest(deficit=deficit), patch.object(sys, "argv", args):
                with redirect_stdout(output):
                    fees.main()
                self.assertIn(f"({trx} TRX)", output.getvalue())
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
