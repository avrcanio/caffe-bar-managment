from datetime import datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase
from openpyxl import Workbook

from sales.remaris_importer import _parse_sales_report


class RemarisReportFormatsTests(SimpleTestCase):
    def test_xls_and_xlsx_content_produce_the_same_invoice(self):
        xls = Path(__file__).parent / "fixtures" / "remaris-report.xls"
        with TemporaryDirectory() as directory:
            # The downloader uses .xls for every response, even if it contains XLSX.
            xlsx = Path(directory) / "report.xls"
            workbook = Workbook()
            sheet = workbook.active
            for row in [
                [None, "Račun:", None, 42, None, None, None, None, datetime(2026, 11, 27)],
                [None, None, None, datetime(2026, 11, 27, 13, 30), None, None, None, None, "Ivan"],
                [None, None, None, "Kupac", None, None, None, None, "Lokal"],
                [],
                [None, "Kava", None, None, 1, 10, 2, None, 8],
                [None, None, None, None, None, None, "Ukupno:", None, 8],
            ]:
                sheet.append(row)
            workbook.save(xlsx)
            workbook.close()
            xls_invoices = _parse_sales_report(xls)
            self.assertEqual(xls_invoices, _parse_sales_report(xlsx))
        self.assertEqual(len(xls_invoices), 1)
        self.assertEqual(xls_invoices[0].rm_number, 42)
        self.assertEqual(xls_invoices[0].total_amount, Decimal("8"))
        self.assertEqual(xls_invoices[0].items[0].product_name, "Kava")
