#!/usr/bin/env python3

from utils.statement_parser import parse_text_lines, parse_csv_bytes
from io import BytesIO

SAMPLE_TEXT = """
22/11/2024 ZOMATO DELIVERY ORD 425.50 87234.25
22/11/2024 ZOMATO DELIVERY ORD 425.50 87234.25
22-11-2024 SALARY CREDIT 50000.00 137234.25
23/11/2024 AMAZON PURCHASE 2145.00 135089.25
23/11/2024 ATM WITHDRAWAL 10000.00 125089.25
24/11/2024 UPI PAYTM PAYMENT 287.50 119801.75
Invalid header line - Statement for Nov
27/11/2024 PAYMENT RECEIVED CR 1200.00 118601.75
28/11/2024 NSE EQUITY PURCHASE 4299.50 106146.51
29/11/2024 HDFC BANK IMPS TO SELF 5,000.00 101146.51
30/11/2024 DOMINOS PIZZA 549.00 100597.51
01/12/2024 FLIPKART ORDER 4,299.50 96,298.01
02/12/2024 SBI ATM WDL 2,000.00 94,298.01
03/12/2024 PAYTM UPI -123.45 94,174.56
04/12/2024 CREDIT CARD PAYMENT CR 15,000.00 109,174.56
"""

print("Parsing text lines sample:\n")
res = parse_text_lines(SAMPLE_TEXT)
for r in res:
    print(r)

print('\nDetailed checks:')
for r in res:
    assert 'tx_date' in r and r['description'] and isinstance(r['amount'], float)
    # amount should not be an extreme balance
    assert abs(r['amount']) < 2000000
    # check a few category expectations
    desc = r['description'].lower()
    if 'zomato' in desc or 'swiggy' in desc or 'dominos' in desc:
        assert r['category'].lower() == 'food'
    if 'salary' in desc:
        assert r['category'].lower() == 'salary'
    if 'flipkart' in desc or 'amazon' in desc:
        assert r['category'].lower() in ('shopping',)
    if 'atm' in desc:
        assert r['category'].lower() == 'atm'
    if 'paytm' in desc or 'upi' in desc:
        assert r['category'].lower() == 'upi'
print('All line tests passed')

print("\nCSV fallback test:\n")
CSV = "date,description,credit,debit\n22/11/2024,ZOMATO DELIVERY ORD,,425.50\n22/11/2024,SALARY CREDIT,50000.00,\n"
print(parse_csv_bytes(CSV.encode('utf-8')))
