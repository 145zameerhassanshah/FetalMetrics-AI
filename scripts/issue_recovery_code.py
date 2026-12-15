"""Trusted local operator only. Verify identity before issuing a recovery code."""
from backend.modules.accounts.service import issue_recovery_code

def main():
    print('Local operator: verify the account holder before continuing.')
    email=input('Account email: ').strip()
    if input('Identity verified? Type YES: ').strip()!='YES':
        raise SystemExit('Cancelled.')
    try:
        token=issue_recovery_code(email)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    print('One-time code (valid 15 minutes). Deliver privately, never in a public message:')
    print(token)

if __name__=='__main__':main()
