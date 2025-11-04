from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time
from fuzzywuzzy import fuzz
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Load Excel file
excel_path = 'webscraping.xlsx'
df = pd.read_excel(excel_path)

# Initialize the web driver
options = webdriver.ChromeOptions()
options.add_argument('--headless')  # Run in headless mode
options.add_argument('--disable-gpu')  # Disable GPU for headless
options.add_argument('--no-sandbox')  # Bypass OS security model
driver = webdriver.Chrome(options=options)
driver.get('https://www.knowyourgst.com/gst-number-search/by-name-pan/#google_vignette')

# Initialize result storage
results = []

def click_search_button(driver):
    """Click the search button with retry logic."""
    try:
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//input[@value="Search GST number"]'))
        )
        search_button.click()
    except StaleElementReferenceException:
        logging.warning("Stale element detected. Retrying...")
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//input[@value="Search GST number"]'))
        )
        search_button.click()

try:
    for company in df['Company Name']:
        logging.info(f"Searching for: {company}")

        # Locate the search box
        search_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'gstnumber'))
        )

        # Clear and enter the company name
        search_box.clear()
        search_box.send_keys(company)

        # Click the search button
        click_search_button(driver)

        # Scroll down to bypass ads and load results
        driver.execute_script("window.scrollBy(0, 1000);")

        # Wait for results to load
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//div[@id="searchresult"]'))
            )

            # Extract results
            results_divs = driver.find_elements(By.XPATH, '//div[@id="searchresult"]')
            for div in results_divs:
                try:
                    name = div.find_element(By.TAG_NAME, 'h5').text
                    details = div.find_element(By.CLASS_NAME, 'black-text').text
                    lines = details.split(',')
                    state = lines[0].strip()
                    gst_number = lines[1].strip() if len(lines) > 1 else ''

                    # Fuzzy match
                    if fuzz.partial_ratio(company.lower(), name.lower()) > 80:
                        result_entry = {
                            'Company Name': company,
                            'GST Name': name,
                            'State': state,
                            'GST Number': gst_number
                        }
                        results.append(result_entry)
                        logging.info(f"Match found: {result_entry}")
                except Exception as e:
                    logging.error(f"Error extracting data for {company}: {e}")
        except TimeoutException:
            logging.warning(f"No results found for {company}")

        # Wait a bit before the next search
        time.sleep(5)

finally:
    driver.quit()

# Save results to Excel
output_df = pd.DataFrame(results)
output_path = 'gst_results.xlsx'
output_df.to_excel(output_path, index=False)

logging.info(f"Results saved to {output_path}")
