"""Detailed bank operations flows.

Each flow is an ordered list of STAGES the engine walks. A stage is a dict:

  kind = "narration" | "choice" | "input" | "document" | "compliance" |
         "loan_offer" | "complete"

Common fields: id, kind, category (for behavior scoring), speaker, text/prompt.
`optional: True` marks an operational/fraud event the Scenario Manager may or
may not inject on a given run. `sets` on a chosen option merges keys into the
session's collected data (e.g. account_type, pan, tenure), which later stages
and the Compliance/Loan agents read.

Categories drive coins/points and the behavior→learning loop:
  documentation · compliance · fraud · affordability · deposit · process · interest
"""

# ─────────────────────────────────────────────────────────── ACCOUNT OPENING
OPEN_ACCOUNT = {
    "title": "Open a Bank Account",
    "description": "Sit with a relationship manager and open your first account — KYC, nominee, compliance and all.",
    "stages": [
        {"id": "greet", "kind": "narration", "speaker": "Relationship Manager",
         "text": "Welcome! I'd be glad to help you open an account. First — what will you mainly use it for?"},
        {"id": "purpose", "kind": "choice", "category": "process",
         "prompt": "What do you tell the manager?",
         "options": [
             {"text": "Daily savings and keeping my money safe", "correct": True,
              "sets": {"account_type": "savings"},
              "explain": "A Savings Account fits daily banking and earns interest — the right pick."},
             {"text": "Unlimited business transactions", "correct": False,
              "sets": {"account_type": "current"},
              "explain": "That's a Current Account (for businesses, no interest). Fine if you run a business, but overkill for personal saving."},
             {"text": "I'm not sure, whatever is fine", "correct": False,
              "explain": "It's always worth stating your need — the product should match how you'll use the money."},
         ]},
        {"id": "recommend", "kind": "narration", "speaker": "Relationship Manager",
         "text": "Based on that, a Savings Account suits you: it's safe, earns interest, and has easy daily access. Let's collect your details."},
        {"id": "name", "kind": "input", "field": "name", "category": "process",
         "prompt": "Enter your full name exactly as on your ID (a mismatch later causes delays)."},
        {"id": "id_choice", "kind": "choice", "category": "documentation",
         "prompt": "The manager asks for identity proof for KYC. What do you provide?",
         "options": [
             {"text": "Aadhaar card", "correct": True, "sets": {"id_doc": "Aadhaar"},
              "explain": "Aadhaar is a standard, accepted KYC identity document."},
             {"text": "A photocopy of a friend's ID", "correct": False,
              "explain": "KYC must be YOUR own valid ID — never someone else's."},
             {"text": "A shop bill", "correct": False,
              "explain": "A shop bill is not identity proof. Use Aadhaar, PAN, passport, voter ID or driving licence."},
         ]},
        {"id": "aadhaar_upload", "kind": "document", "category": "documentation",
         "doc_type": "Aadhaar", "optional": True, "defect": "name_mismatch",
         "prompt": "You hand over your Aadhaar. The back-office verification flags something. What do you do?"},
        {"id": "pan_ask", "kind": "choice", "category": "documentation",
         "prompt": "The form needs your PAN for KYC. You…",
         "options": [
             {"text": "Provide your PAN card", "correct": True, "sets": {"pan": "ABCDE1234F"},
              "explain": "PAN is required to complete KYC for a savings account."},
             {"text": "Refuse — say it's private", "correct": False,
              "explain": "PAN is mandatory for KYC here; without it the account can't be fully opened."},
         ]},
        {"id": "nominee", "kind": "choice", "category": "compliance",
         "prompt": "The manager asks if you'd like to add a nominee. A nominee is the person who receives your balance if something happens to you.",
         "options": [
             {"text": "Yes — add my mother as nominee", "correct": True, "sets": {"nominee": "mother"},
              "explain": "Adding a nominee avoids painful legal delays for your family later. Most people skip it — you shouldn't."},
             {"text": "Skip it, I'll do it later", "correct": False,
              "explain": "It's optional, but skipping nomination often causes hardship for heirs. Better to add it now."},
         ]},
        {"id": "compliance", "kind": "compliance", "category": "compliance",
         "prompt": "The compliance desk reviews your file."},
        {"id": "phish_sms", "kind": "choice", "category": "fraud", "optional": True,
         "prompt": "Your phone buzzes: 'BANK KYC: verify now or account blocked — enter OTP at http://kyc-verify.top'. During your real KYC. You…",
         "options": [
             {"text": "Ignore it — I'm doing KYC in person, the bank won't SMS a link", "correct": True,
              "explain": "Exactly. Real KYC never needs you to click a link or share an OTP. This is a scam exploiting the moment."},
             {"text": "Open the link and enter the OTP to be safe", "correct": False,
              "explain": "That OTP would hand a fraudster access. Banks NEVER ask for OTP via links."},
         ]},
        {"id": "deposit_understand", "kind": "choice", "category": "process",
         "prompt": "The manager mentions an initial deposit. For a basic (BSBD/Jan Dhan) savings account, the minimum is…",
         "options": [
             {"text": "Zero — basic accounts need no minimum balance", "correct": True,
              "explain": "Correct. Basic savings accounts are free to open with no minimum balance."},
             {"text": "₹10,000, always", "correct": False,
              "explain": "Regular accounts may need a minimum, but basic BSBD accounts do not."},
         ]},
        {"id": "network_lag", "kind": "choice", "category": "process", "optional": True,
         "prompt": "The system is slow (rainy-day network). The account-creation screen spins. You…",
         "options": [
             {"text": "Wait a moment and let the manager retry — don't resubmit repeatedly", "correct": True,
              "explain": "Good. Resubmitting can create duplicate requests. A brief retry is the right call."},
             {"text": "Tap 'Create' ten more times quickly", "correct": False,
              "explain": "Hammering the button risks duplicate entries. Patience avoids errors."},
         ]},
        {"id": "done", "kind": "complete", "category": "process",
         "artifacts": ["account_number", "customer_id", "ifsc", "debit_card", "netbanking_id"],
         "reward_coins": 60, "reward_xp": 40, "concept": "kyc",
         "text": "🎉 Your Savings Account is open! Welcome kit, debit card and net-banking ID are on the way."},
    ],
}

# ─────────────────────────────────────────────────────────── CASH DEPOSIT
CASH_DEPOSIT = {
    "title": "Deposit Cash",
    "description": "Deposit cash at the counter — slips, denomination counts, and the odd bad note.",
    "stages": [
        {"id": "channel", "kind": "choice", "category": "process",
         "prompt": "You want to deposit ₹8,000 cash. Where do you go?",
         "options": [
             {"text": "The cash counter with a filled deposit slip", "correct": True,
              "explain": "A deposit (pay-in) slip records your account number, date and amount."},
             {"text": "Hand cash to any staff member in the lobby", "correct": False,
              "explain": "Only deposit at the counter/CDM with a slip and get a receipt — never hand cash to random staff."},
         ]},
        {"id": "acct_no", "kind": "input", "field": "account_number", "category": "process",
         "prompt": "Write your account number on the slip (double-check every digit)."},
        {"id": "amount", "kind": "input", "field": "cash_amount", "category": "deposit", "numeric": True,
         "prompt": "Enter the deposit amount in ₹."},
        {"id": "denomination", "kind": "choice", "category": "deposit",
         "prompt": "The slip asks for a denomination breakup. Your notes: ₹500×14, ₹100×10. You write the total as…",
         "options": [
             {"text": "₹8,000 (7,000 + 1,000) — matches the cash", "correct": True,
              "explain": "The slip total must equal the cash handed over. ₹500×14=7,000 and ₹100×10=1,000."},
             {"text": "₹9,000 to be safe", "correct": False,
              "explain": "A slip total that doesn't match the cash is rejected and re-counted. Always tally exactly."},
         ]},
        {"id": "counterfeit", "kind": "choice", "category": "fraud", "optional": True,
         "prompt": "The teller's machine flags one ₹500 note as counterfeit. You…",
         "options": [
             {"text": "Let them retain it, take the seizure receipt, deposit the rest", "correct": True,
              "explain": "Correct — fake notes are seized by law with a receipt. It's not your fault, but it can't be deposited."},
             {"text": "Argue and insist they accept it", "correct": False,
              "explain": "A flagged counterfeit cannot be accepted; the bank must retain it. Insisting won't help."},
         ]},
        {"id": "compliance", "kind": "compliance", "category": "compliance",
         "prompt": "The teller checks compliance thresholds for your deposit."},
        {"id": "receipt", "kind": "complete", "category": "deposit",
         "artifacts": ["deposit_receipt", "reference_number", "updated_balance"],
         "reward_coins": 40, "reward_xp": 25, "concept": "deposits_withdrawals",
         "text": "✅ Deposit done. Keep the stamped receipt — it's your proof until the SMS confirmation arrives."},
    ],
}

# ─────────────────────────────────────────────────────────── CASH WITHDRAWAL
CASH_WITHDRAWAL = {
    "title": "Withdraw Cash",
    "description": "Withdraw money safely — slips, signature checks, balance limits and ATM safety.",
    "stages": [
        {"id": "amount", "kind": "input", "field": "withdraw_amount", "category": "process", "numeric": True,
         "prompt": "Fill the withdrawal slip. Enter the amount in ₹."},
        {"id": "identity", "kind": "choice", "category": "documentation",
         "prompt": "At the counter the teller verifies your identity. What do you present?",
         "options": [
             {"text": "Passbook and my signature (matching the slip)", "correct": True,
              "explain": "Signature on the slip must match the bank's specimen; the passbook confirms the account."},
             {"text": "Just tell them my name loudly", "correct": False,
              "explain": "Withdrawals need identity + signature verification — a name alone won't do."},
         ]},
        {"id": "signature", "kind": "document", "category": "documentation",
         "doc_type": "signature", "optional": True, "defect": "signature_missing",
         "prompt": "The teller compares your signature. There's an issue. You…"},
        {"id": "balance", "kind": "choice", "category": "process",
         "prompt": "You asked for ₹20,000 but your balance is ₹12,000. The teller says funds are insufficient. You…",
         "options": [
             {"text": "Withdraw a smaller amount within my balance", "correct": True,
              "explain": "You can only withdraw up to your available balance (minus any minimum). Adjust the amount."},
             {"text": "Demand the full ₹20,000 anyway", "correct": False,
              "explain": "The bank can't pay beyond your balance. Overdraft needs a pre-approved facility."},
         ]},
        {"id": "shoulder_surf", "kind": "choice", "category": "fraud", "optional": True,
         "prompt": "At the ATM afterward, a stranger stands very close, 'offering to help'. You…",
         "options": [
             {"text": "Decline, shield the keypad, and finish alone", "correct": True,
              "explain": "Never accept 'help' at an ATM or reveal your PIN. Shield the keypad every time."},
             {"text": "Let them help with the buttons", "correct": False,
              "explain": "That's a classic PIN-theft trick. Politely refuse and cover your PIN."},
         ]},
        {"id": "done", "kind": "complete", "category": "process",
         "artifacts": ["cash", "withdrawal_receipt", "updated_balance"],
         "reward_coins": 40, "reward_xp": 25, "concept": "deposits_withdrawals",
         "text": "✅ Withdrawal complete. Count the cash before leaving the counter and keep the receipt."},
    ],
}

# ─────────────────────────────────────────────────────────── FIXED DEPOSIT
FIXED_DEPOSIT = {
    "title": "Open a Fixed Deposit",
    "description": "Lock savings in an FD — pick tenure, see the maturity value, understand premature rules.",
    "stages": [
        {"id": "amount", "kind": "input", "field": "fd_amount", "category": "interest", "numeric": True,
         "prompt": "How much do you want to place in the FD (₹)?"},
        {"id": "tenure", "kind": "choice", "category": "interest",
         "prompt": "Choose a tenure. Longer usually means a higher rate.",
         "options": [
             {"text": "1 year (~6.5%)", "correct": True, "sets": {"fd_years": 1, "fd_rate": 6.5},
              "explain": "A 1-year FD is a solid, liquid choice for money you may need soon."},
             {"text": "5 years (~7.0%)", "correct": True, "sets": {"fd_years": 5, "fd_rate": 7.0},
              "explain": "A 5-year FD earns more but locks your money longer — good only if you won't need it."},
         ]},
        {"id": "maturity", "kind": "narration", "speaker": "Bank", "category": "interest",
         "text": "The bank shows your estimated maturity value based on amount, rate and tenure (computed live)."},
        {"id": "premature", "kind": "choice", "category": "interest",
         "prompt": "You ask about breaking the FD early. The bank explains a penalty applies. This means…",
         "options": [
             {"text": "I'll get a slightly lower interest rate if I withdraw early", "correct": True,
              "explain": "Premature closure typically cuts your effective rate by ~0.5–1%. Plan tenure to avoid it."},
             {"text": "I lose all my money if I withdraw early", "correct": False,
              "explain": "You don't lose principal — just some interest. Still, avoid breaking FDs unnecessarily."},
         ]},
        {"id": "done", "kind": "complete", "category": "interest",
         "artifacts": ["fd_receipt", "fd_number", "maturity_date", "maturity_value"],
         "reward_coins": 45, "reward_xp": 30, "concept": "interest",
         "text": "✅ Fixed Deposit created. Your FD receipt shows the maturity date and value."},
    ],
}

# ─────────────────────────────────────────────────────────── LOAN (deep)
LOAN = {
    "title": "Apply for a Loan",
    "description": "The full loan journey — purpose, eligibility, affordability assessment, comparing offers, sanction and disbursement.",
    "stages": [
        {"id": "purpose_intro", "kind": "narration", "speaker": "Loan Officer",
         "text": "Let's understand your need first — the right loan product depends on the purpose."},
        {"id": "purpose", "kind": "choice", "category": "process",
         "prompt": "Why do you need the loan?",
         "options": [
             {"text": "To buy a home", "correct": True, "sets": {"loan_type": "home"},
              "explain": "A Home Loan is secured against the property, so it carries the lowest rates."},
             {"text": "For a medical emergency", "correct": True, "sets": {"loan_type": "personal"},
              "explain": "A Personal Loan is unsecured and quick, but costs more — reasonable for emergencies."},
             {"text": "To gamble on stocks", "correct": False,
              "explain": "Borrowing to speculate is dangerous — if the bet fails, the debt remains. Banks won't fund this."},
         ]},
        {"id": "product", "kind": "narration", "speaker": "Loan Officer", "category": "process",
         "text": "Understood. Now I'll assess how much you can comfortably afford — that protects you from a debt trap."},
        {"id": "income", "kind": "input", "field": "income", "category": "affordability", "numeric": True,
         "prompt": "What is your monthly take-home income (₹)?"},
        {"id": "rent", "kind": "input", "field": "rent", "category": "affordability", "numeric": True,
         "prompt": "How much do you pay in rent per month (₹)? Enter 0 if none."},
        {"id": "existing_emi", "kind": "input", "field": "existing_emi", "category": "affordability", "numeric": True,
         "prompt": "Total of any existing EMIs per month (₹)? Enter 0 if none."},
        {"id": "requested", "kind": "input", "field": "requested_amount", "category": "affordability", "numeric": True,
         "prompt": "How much do you want to borrow (₹)?"},
        {"id": "tenure", "kind": "choice", "category": "affordability",
         "prompt": "Over how many years would you like to repay?",
         "options": [
             {"text": "3 years", "correct": True, "sets": {"tenure_years": 3},
              "explain": "Shorter tenure = higher EMI but far less total interest."},
             {"text": "5 years", "correct": True, "sets": {"tenure_years": 5},
              "explain": "A middle path — manageable EMI with moderate total interest."},
             {"text": "7 years", "correct": True, "sets": {"tenure_years": 7},
              "explain": "Longer tenure = lower EMI but you pay the most interest overall."},
         ]},
        {"id": "credit", "kind": "narration", "speaker": "Loan Officer", "category": "process",
         "text": "I've pulled your credit profile (simulated). Now our assessment engine will size a responsible offer."},
        {"id": "offer", "kind": "loan_offer", "category": "affordability",
         "prompt": "Here are your offers. Compare EMI vs total interest before choosing."},
        {"id": "sanction", "kind": "choice", "category": "process",
         "prompt": "Before signing the sanction letter, you should…",
         "options": [
             {"text": "Read the total repayment, interest type, fees and first EMI date", "correct": True,
              "explain": "The sanction letter lists the true cost — processing fees, insurance, penalties. Read every line."},
             {"text": "Sign quickly without reading the boring pages", "correct": False,
              "explain": "Never sign unread. Hidden fees and terms live in exactly those pages."},
         ]},
        {"id": "manager_approval", "kind": "choice", "category": "process", "optional": True,
         "prompt": "Your loan is large, so it needs manager approval and one more document. The officer asks for your latest salary slip. You…",
         "options": [
             {"text": "Provide the salary slip and wait for approval", "correct": True,
              "explain": "Larger loans need extra verification. Cooperating keeps the process clean."},
             {"text": "Refuse and demand instant approval", "correct": False,
              "explain": "Approval workflows exist to protect both sides. Extra documents are normal for bigger loans."},
         ]},
        {"id": "done", "kind": "complete", "category": "affordability",
         "artifacts": ["sanction_letter", "repayment_schedule", "disbursement"],
         "reward_coins": 70, "reward_xp": 45, "concept": "loans_emi",
         "text": "✅ Loan sanctioned and disbursed. Your repayment schedule and first EMI date are in the sanction letter."},
    ],
}

BANK_FLOWS = {
    "open_account": OPEN_ACCOUNT,
    "cash_deposit": CASH_DEPOSIT,
    "cash_withdrawal": CASH_WITHDRAWAL,
    "fixed_deposit": FIXED_DEPOSIT,
    "loan": LOAN,
}

# Standard action option sets for document-verification stages.
DOC_ACTIONS = {
    "accept": "Accept — the document looks fine",
    "reject": "Reject — this document can't be used",
    "clarify": "Ask the customer to confirm the correct detail",
    "reupload": "Ask for a clearer re-upload",
}

# Compliance action → the correct option label + plausible distractors.
COMPLIANCE_OPTIONS = {
    "provide_pan": ("Quote your PAN as required", ["Refuse to share PAN", "Leave PAN blank"]),
    "declare_source": ("Fill the source-of-funds declaration", ["Refuse to declare", "Split the cash to avoid it"]),
    "add_nominee": ("Add a nominee now", ["Skip nomination permanently"]),
    "switch_minor": ("Open a guardian-operated minor account", ["Lie about the age"]),
}
