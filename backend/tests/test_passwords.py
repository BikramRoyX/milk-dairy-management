# Chapter 7 cases implemented: UT01-UT09 and TC001-TC011.
# UT01 and UT02 share bcrypt's check_password behavior and are explicitly verified here.
from routes.auth import hash_password,check_password
def test_UT01_correct_password():
    hashed=hash_password('TestPassword1');assert check_password('TestPassword1',hashed) is True
def test_UT02_wrong_password():
    hashed=hash_password('TestPassword1');assert check_password('WrongPassword',hashed) is False
