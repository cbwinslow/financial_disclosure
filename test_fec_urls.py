#!/usr/bin/env python3
import requests

# Test the correct FEC bulk data URL format with redirects
test_urls = [
    'https://www.fec.gov/files/bulk-downloads/2024/indiv24.zip',
    'https://www.fec.gov/files/bulk-downloads/2024/indiv242.zip',
]

for url in test_urls:
    try:
        response = requests.head(url, timeout=10, allow_redirects=True)
        print(f'{url}: {response.status_code}')
        if response.status_code == 200:
            print(f'  Content-Length: {response.headers.get("content-length", "Unknown")}')
    except Exception as e:
        print(f'{url}: ERROR - {e}')