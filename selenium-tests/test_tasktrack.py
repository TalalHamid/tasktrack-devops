"""Selenium tests for the deployed TaskTrack web application."""
import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")
WAIT_SECONDS = 15


@pytest.fixture
def driver():
    """Start a headless browser on the home page, and close it afterwards."""
    options = webdriver.ChromeOptions()
    options.binary_location = os.environ.get("CHROME_BIN", "/usr/bin/chromium")
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    service = Service(os.environ.get("CHROMEDRIVER", "/usr/bin/chromedriver"))
    browser = webdriver.Chrome(service=service, options=options)
    browser.get(BASE_URL)
    yield browser
    browser.quit()


def task_xpath(title):
    """Return the XPath of the list item that shows this title."""
    return f"//li[span[@class='title' and text()='{title}']]"


def add_task(driver, title):
    """Type a title, submit the form and wait for the result message."""
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "add-button").click()
    return WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, "message"))
    ).text


def test_home_page_loads(driver):
    """The home page opens and shows the add-task form."""
    assert driver.title == "TaskTrack"
    assert driver.find_element(By.ID, "title").is_displayed()
    assert driver.find_element(By.ID, "add-button").is_displayed()


def test_added_task_is_stored_in_database(driver):
    """A new task is still there after the page is loaded again."""
    title = f"Selenium {uuid.uuid4().hex[:8]}"
    assert add_task(driver, title) == "Task added."
    driver.get(BASE_URL)
    assert len(driver.find_elements(By.XPATH, task_xpath(title))) == 1


def test_empty_title_is_rejected(driver):
    """A blank title shows an error message."""
    assert add_task(driver, "   ") == "Task title cannot be empty."


def test_task_can_be_deleted(driver):
    """A deleted task disappears from the list."""
    title = f"Selenium {uuid.uuid4().hex[:8]}"
    add_task(driver, title)
    task = driver.find_element(By.XPATH, task_xpath(title))
    task.find_element(By.CLASS_NAME, "delete").click()
    WebDriverWait(driver, WAIT_SECONDS).until(
        EC.invisibility_of_element_located((By.XPATH, task_xpath(title)))
    )
    driver.get(BASE_URL)
    assert not driver.find_elements(By.XPATH, task_xpath(title))
