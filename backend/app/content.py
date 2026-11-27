"""Seed content library.

Deterministic content that the agents select from and adapt. When a
GEMINI_API_KEY is configured the agents enrich/personalize this content;
without a key everything still works end-to-end.
"""

# ---------------------------------------------------------------- questions
# Each question: id, text, options, correct index, weight, tags (profile match)
QUESTION_BANK = [
    {"id": "q_budget_1", "text": "If you earn 10,000 per month and spend 9,500, how much can you save monthly?",
     "options": ["500", "1,500", "9,500", "Nothing"], "correct": 0, "weight": 1.0,
     "tags": ["low_income", "student", "general"]},
    {"id": "q_budget_2", "text": "What is a budget?",
     "options": ["A plan for your income and spending", "A type of bank account", "A government tax", "A loan"],
     "correct": 0, "weight": 1.0, "tags": ["general", "student", "low_income"]},
    {"id": "q_save_1", "text": "An emergency fund should ideally cover how many months of expenses?",
     "options": ["3-6 months", "1 week", "10 years", "No need for one"], "correct": 0, "weight": 1.2,
     "tags": ["general", "irregular_income", "seasonal"]},
    {"id": "q_bank_1", "text": "What does KYC stand for at a bank?",
     "options": ["Know Your Customer", "Keep Your Cash", "Key Yearly Charge", "Know Your Credit"],
     "correct": 0, "weight": 1.0, "tags": ["general", "unbanked"]},
    {"id": "q_bank_2", "text": "Which document is commonly used as ID proof to open a bank account in India?",
     "options": ["Aadhaar card", "Movie ticket", "Electricity bill only", "School report card"],
     "correct": 0, "weight": 1.0, "tags": ["general", "unbanked", "low_income"]},
    {"id": "q_interest_1", "text": "If you deposit 1,000 at 10% simple interest per year, how much interest after 1 year?",
     "options": ["100", "10", "1,000", "110"], "correct": 0, "weight": 1.3,
     "tags": ["general", "student", "salaried"]},
    {"id": "q_interest_2", "text": "Compound interest means:",
     "options": ["You earn interest on interest", "Interest is fixed forever", "You pay double tax", "Interest only on withdrawals"],
     "correct": 0, "weight": 1.5, "tags": ["salaried", "business", "general"]},
    {"id": "q_loan_1", "text": "What is an EMI?",
     "options": ["A fixed monthly loan repayment", "A type of savings account", "A tax refund", "A bank charge for ATM use"],
     "correct": 0, "weight": 1.3, "tags": ["general", "salaried", "business"]},
    {"id": "q_loan_2", "text": "A loan with 36% yearly interest versus one with 12% yearly interest — which costs less?",
     "options": ["12% loan", "36% loan", "Both cost the same", "Depends on the moon"],
     "correct": 0, "weight": 1.2, "tags": ["low_income", "irregular_income", "general"]},
    {"id": "q_fraud_1", "text": "You get an SMS: 'Your account is blocked! Click this link and enter your PIN.' What do you do?",
     "options": ["Never click; contact the bank directly", "Click quickly and enter PIN", "Forward it to friends", "Reply with your account number"],
     "correct": 0, "weight": 1.5, "tags": ["general", "low_income", "unbanked"]},
    {"id": "q_invest_1", "text": "Which is generally the LEAST risky?",
     "options": ["Fixed deposit at a regulated bank", "A stranger's 'double your money' scheme", "Betting", "Lending to unknown people online"],
     "correct": 0, "weight": 1.4, "tags": ["salaried", "business", "general"]},
    {"id": "q_invest_2", "text": "Diversification means:",
     "options": ["Spreading money across different investments", "Buying only one stock", "Keeping all cash at home", "Investing only in gold"],
     "correct": 0, "weight": 1.6, "tags": ["salaried", "business"]},
    {"id": "q_insure_1", "text": "The main purpose of insurance is:",
     "options": ["Protection against large unexpected losses", "Guaranteed profit", "Avoiding all taxes", "A gift from the government"],
     "correct": 0, "weight": 1.3, "tags": ["general", "seasonal", "business"]},
    {"id": "q_infl_1", "text": "If prices rise 10% per year and your money is under the mattress, its buying power:",
     "options": ["Falls", "Rises", "Stays the same", "Doubles"], "correct": 0, "weight": 1.4,
     "tags": ["salaried", "business", "general"]},
]

# ---------------------------------------------------------------- concepts
CONCEPT_PREREQS = {
    "budgeting": [],
    "saving": ["budgeting"],
    "banking_basics": [],
    "kyc": ["banking_basics"],
    "deposits_withdrawals": ["banking_basics"],
    "interest": ["saving"],
    "compound_interest": ["interest"],
    "loans_emi": ["interest"],
    "fraud_awareness": [],
    "insurance": ["saving"],
    "inflation": ["saving"],
    "investing_basics": ["compound_interest", "inflation"],
    "diversification": ["investing_basics"],
    "stock_market": ["diversification"],
}

# ---------------------------------------------------------------- lessons
LESSONS = {
    "l_budget": {
        "id": "l_budget", "concept": "budgeting", "tier": "low", "title": "Making Your First Budget",
        "body": ("A budget is simply a plan: money in, money out. Write down what you earn each month. "
                 "Then list what you must spend (food, rent, travel). What remains is what you can save. "
                 "Even saving 50 rupees a week builds a habit. Rule of thumb: needs first, savings second, wants last."),
        "quiz": [
            {"q": "What comes FIRST in a budget?", "options": ["Needs like food and rent", "Wants like movies", "Lottery tickets", "Gifts"], "correct": 0},
            {"q": "A budget tracks:", "options": ["Money in and money out", "Only spending", "Only your salary", "Your neighbour's money"], "correct": 0},
        ],
    },
    "l_saving": {
        "id": "l_saving", "concept": "saving", "tier": "low", "title": "Why and How to Save",
        "body": ("Savings protect you when life surprises you — illness, repairs, a bad season. Aim for an emergency "
                 "fund of 3-6 months of expenses, built slowly. Keep it somewhere safe and separate, like a bank "
                 "savings account, so you are not tempted to spend it."),
        "quiz": [
            {"q": "An emergency fund should cover:", "options": ["3-6 months of expenses", "1 day", "20 years", "Nothing"], "correct": 0},
            {"q": "Best place for emergency savings?", "options": ["A bank savings account", "Under the pillow", "Lent to a friend", "Lottery"], "correct": 0},
        ],
    },
    "l_bank_basics": {
        "id": "l_bank_basics", "concept": "banking_basics", "tier": "low", "title": "What a Bank Does For You",
        "body": ("A bank keeps your money safe, pays you interest, and gives you tools: a savings account for daily "
                 "money, fixed deposits for money you won't need soon, and loans when you need to borrow. Your money "
                 "in a regulated bank is protected — unlike cash at home which can be lost or stolen."),
        "quiz": [
            {"q": "Money in a regulated bank is:", "options": ["Safer than cash at home", "Always losing value", "Free for the bank to keep", "Only for rich people"], "correct": 0},
        ],
    },
    "l_kyc": {
        "id": "l_kyc", "concept": "kyc", "tier": "low", "title": "KYC: Opening Your Account",
        "body": ("KYC means 'Know Your Customer' — the bank checks who you are. You typically need: an ID proof "
                 "(Aadhaar/PAN), an address proof, and a photo. The bank staff will help you fill one form. "
                 "It is free to ask questions — never pay anyone extra 'fees' to open a basic account."),
        "quiz": [
            {"q": "KYC stands for:", "options": ["Know Your Customer", "Keep Your Cash", "Kind Yearly Credit", "Key Your Card"], "correct": 0},
            {"q": "Which is a valid ID proof?", "options": ["Aadhaar card", "Bus ticket", "A selfie", "Shopping bill"], "correct": 0},
        ],
    },
    "l_interest": {
        "id": "l_interest", "concept": "interest", "tier": "intermediate", "title": "Interest: Money That Grows",
        "body": ("Interest is what the bank pays you for keeping money with them — or what you pay when you borrow. "
                 "10% yearly interest on 1,000 gives you 100 in a year. When borrowing, a higher interest rate means "
                 "you pay back much more. Always compare rates before taking any loan."),
        "quiz": [
            {"q": "1,000 at 10% simple interest for 1 year earns:", "options": ["100", "10", "500", "1,000"], "correct": 0},
        ],
    },
    "l_compound": {
        "id": "l_compound", "concept": "compound_interest", "tier": "intermediate", "title": "The Magic of Compounding",
        "body": ("Compound interest means you earn interest on your interest. 1,000 at 10% becomes 1,100 in year one, "
                 "then 1,210 in year two — the growth accelerates. Starting early matters more than starting big. "
                 "This is also why high-interest debt grows dangerously fast."),
        "quiz": [
            {"q": "Compound interest means:", "options": ["Interest earns interest", "Fixed interest forever", "No interest", "Interest paid only once"], "correct": 0},
            {"q": "Who benefits most from compounding?", "options": ["Someone who starts saving early", "Someone who never saves", "Only banks", "Only the government"], "correct": 0},
        ],
    },
    "l_loans": {
        "id": "l_loans", "concept": "loans_emi", "tier": "intermediate", "title": "Loans and EMI, Explained Simply",
        "body": ("An EMI is a fixed monthly repayment covering part of the loan plus interest. Before borrowing, ask: "
                 "What is the total I will repay? Can I afford the EMI even in a bad month? Regulated banks are "
                 "safer than informal moneylenders whose rates can trap you in debt."),
        "quiz": [
            {"q": "EMI is:", "options": ["A fixed monthly repayment", "A savings scheme", "A tax", "A bank gift"], "correct": 0},
            {"q": "Safer place to borrow from?", "options": ["A regulated bank", "An unknown app promising instant cash", "A stranger", "A lottery"], "correct": 0},
        ],
    },
    "l_fraud": {
        "id": "l_fraud", "concept": "fraud_awareness", "tier": "low", "title": "Spotting Money Fraud",
        "body": ("Fraudsters create urgency: 'Account blocked!', 'You won a prize!', 'Pay now or lose everything!'. "
                 "Real banks NEVER ask for your PIN, OTP, or password. Never click links in unexpected messages. "
                 "When in doubt, visit the bank branch or call the number on the back of your card."),
        "quiz": [
            {"q": "Your bank asks for your OTP by SMS link. This is:", "options": ["A scam — banks never do this", "Normal", "A reward", "A tax notice"], "correct": 0},
            {"q": "Fraud messages usually create:", "options": ["Urgency and fear", "Calm", "Boredom", "Nothing"], "correct": 0},
        ],
    },
    "l_inflation": {
        "id": "l_inflation", "concept": "inflation", "tier": "intermediate", "title": "Inflation: The Silent Thief",
        "body": ("Inflation means prices rise over time, so the same money buys less. Cash sitting idle loses buying "
                 "power every year. This is why savings should at least earn interest — to keep pace with rising prices."),
        "quiz": [
            {"q": "With 10% inflation, idle cash:", "options": ["Loses buying power", "Gains value", "Stays equal", "Doubles"], "correct": 0},
        ],
    },
    "l_invest_basics": {
        "id": "l_invest_basics", "concept": "investing_basics", "tier": "advanced", "title": "Investing Basics",
        "body": ("Investing means putting money to work so it can grow faster than inflation. Every investment "
                 "carries risk — usually, higher potential returns mean higher risk. Golden rules: understand what "
                 "you buy, never invest money you need next month, and be suspicious of 'guaranteed' high returns. "
                 "This is education, not advice — always research before any real decision."),
        "quiz": [
            {"q": "Higher potential returns usually mean:", "options": ["Higher risk", "No risk", "Guaranteed profit", "Free money"], "correct": 0},
            {"q": "'Guaranteed 50% monthly returns' is most likely:", "options": ["A scam", "A great deal", "A bank product", "Government scheme"], "correct": 0},
        ],
    },
    "l_diversify": {
        "id": "l_diversify", "concept": "diversification", "tier": "advanced", "title": "Don't Put All Eggs in One Basket",
        "body": ("Diversification spreads your money across different investments so one failure doesn't sink you. "
                 "A mix of safe (deposits), medium (funds), and growth (equity) suits different goals and timelines. "
                 "Concentrating everything in one stock is gambling, not investing."),
        "quiz": [
            {"q": "Diversification means:", "options": ["Spreading across investments", "One single stock", "All cash", "All gold"], "correct": 0},
        ],
    },
    "l_stock_market": {
        "id": "l_stock_market", "concept": "stock_market", "tier": "advanced", "title": "How the Stock Market Works",
        "body": ("A stock is a small ownership share in a company. Prices move with company performance, news, and "
                 "emotion. Markets fall sometimes — panic selling during a dip locks in losses, while disciplined "
                 "investors think long-term. Practice in the FinBuddy simulator before ever considering real markets."),
        "quiz": [
            {"q": "During a market crash, panic selling:", "options": ["Locks in your losses", "Guarantees profit", "Is always right", "Has no effect"], "correct": 0},
            {"q": "A stock represents:", "options": ["Ownership in a company", "A loan to your neighbour", "A lottery ticket", "A bank account"], "correct": 0},
        ],
    },
}

# Story layer — a recurring protagonist (Meena, a young tailor) whose journey
# runs through the lessons so the plan reads like a story, not a textbook.
LESSON_STORIES = {
    "l_budget": ("Meena earns ₹9,000 a month stitching clothes, but by month-end her purse is always empty and "
                 "she can't say where it went. One evening her friend Rekha shows her a simple trick: on one page "
                 "she writes what comes IN, on the other what goes OUT. Suddenly Meena can SEE her money — and "
                 "spots ₹600 slipping away on things she didn't even remember buying."),
    "l_saving": ("A month later, Meena's sewing machine belt snaps. Repair: ₹1,500 — money she doesn't have. She "
                 "borrows it at painful interest. 'Never again,' she decides. She starts tucking away just ₹50 each "
                 "week into a separate box she calls her 'rainy-day fund'. Small, boring, steady — but it grows."),
    "l_bank_basics": ("Meena's cash box at home worries her — what if it's stolen? Rekha takes her to a bank. 'Here "
                      "your money is safe, it even earns a little extra called interest, and no one can take it,' the "
                      "manager explains. Meena realises a bank is not just for rich people; it's a tool for her too."),
    "l_kyc": ("At the bank counter Meena feels nervous — so many forms! But the staff smiles: 'Just your Aadhaar, a "
              "photo, and one form. We call it KYC — Know Your Customer.' Someone outside offers to 'speed it up' for "
              "₹500. Meena refuses — a basic account is free, and she now knows it."),
    "l_interest": ("Meena's rainy-day box is now in the bank. After a few months she notices ₹1,000 has quietly "
                   "become ₹1,050. 'Where did the extra ₹50 come from?' The manager smiles: 'That's interest — the "
                   "bank pays you for keeping money with them.' Meena grins: her money is finally working for HER."),
    "l_compound": ("Meena keeps her savings untouched. Year one: ₹1,000 → ₹1,100. Year two the growth is bigger — "
                   "₹1,210 — because now even the interest earns interest. Rekha calls it 'the snowball'. Meena "
                   "understands: the earlier she starts, the bigger the snowball rolls."),
    "l_loans": ("Meena dreams of a second sewing machine to take more orders. A neighbour offers a loan at '2% a "
                "month'. She almost says yes — until she calculates: that's 24% a YEAR! The bank offers a fair rate "
                "with a clear EMI she can afford even in a slow month. She chooses wisely."),
    "l_fraud": ("One morning Meena's phone buzzes: 'Your account is BLOCKED! Click here and enter your OTP.' Her "
                "heart races. But she remembers — a real bank NEVER asks for an OTP through a link. She deletes it, "
                "calls the bank's real number, and protects everything she worked for."),
    "l_inflation": ("Meena notices the same bag of rice that cost ₹40 last year now costs ₹44. 'My money buys less!' "
                    "That's inflation. She learns that cash hiding under the mattress silently loses value — so her "
                    "savings must at least earn interest to keep up with rising prices."),
    "l_invest_basics": ("Meena's business is thriving; she has savings beyond her rainy-day fund. A stranger promises "
                        "'double your money in a month!' She's tempted — then recalls: higher returns mean higher "
                        "risk, and 'guaranteed double' is the oldest trick of scammers. She invests only in what she "
                        "understands."),
    "l_diversify": ("Meena thinks of putting all her savings into one friend's business. Rekha warns: 'If it fails, "
                    "you lose everything.' Instead Meena spreads her money — some safe in deposits, some in a simple "
                    "fund. One basket dropping no longer means all her eggs break."),
    "l_stock_market": ("Meena finally explores the share market — carefully, in the FinBuddy simulator first. When "
                       "prices suddenly fall, she watches others panic-sell at a loss. She stays calm, remembering "
                       "markets recover over time. Discipline, not fear, guides her."),
}
for _lid, _story in LESSON_STORIES.items():
    if _lid in LESSONS:
        LESSONS[_lid]["story"] = _story

TIER_MODULES = {
    "low": [
        {"id": "m_foundations", "title": "Money Foundations", "lessons": ["l_budget", "l_saving", "l_fraud"]},
        {"id": "m_banking", "title": "Your First Bank Account", "lessons": ["l_bank_basics", "l_kyc"]},
    ],
    "intermediate": [
        {"id": "m_growth", "title": "Making Money Grow", "lessons": ["l_interest", "l_compound", "l_inflation"]},
        {"id": "m_borrowing", "title": "Borrowing Safely", "lessons": ["l_loans", "l_fraud"]},
    ],
    "advanced": [
        {"id": "m_investing", "title": "Investing Foundations", "lessons": ["l_invest_basics", "l_diversify"]},
        {"id": "m_markets", "title": "Understanding Markets", "lessons": ["l_stock_market"]},
    ],
    "expert": [
        {"id": "m_markets_x", "title": "Market Mastery Practice", "lessons": ["l_stock_market", "l_diversify"]},
    ],
}

# ---------------------------------------------------------------- bank sim
BANK_SCENARIOS = {
    "open_account": {
        "id": "open_account", "title": "Open a Savings Account (KYC)",
        "description": "Walk through opening your first bank account, step by step.",
        "steps": [
            {"prompt": "You enter the bank. Where do you go first?",
             "options": ["The help desk / 'May I Help You' counter", "The manager's cabin directly", "Walk out", "The ATM"],
             "correct": 0, "explain": "The help desk guides every new visitor. Staff there will give you the right form."},
            {"prompt": "The staff asks for ID proof for KYC. What do you hand over?",
             "options": ["Aadhaar card (or PAN card)", "A movie ticket", "Cash", "Nothing, KYC is optional"],
             "correct": 0, "explain": "Aadhaar or PAN are standard KYC identity documents."},
            {"prompt": "The form asks for a 'nominee'. Who is that?",
             "options": ["The person who receives the money if something happens to you", "The bank manager", "A witness", "A government officer"],
             "correct": 0, "explain": "A nominee is your chosen person to receive the account balance — usually family."},
            {"prompt": "Staff asks for an initial deposit for the account. A basic (BSBD/Jan Dhan) account needs:",
             "options": ["Zero balance — basic accounts are free to open", "10,000 minimum", "A gold coin", "A loan first"],
             "correct": 0, "explain": "Basic savings accounts (like Jan Dhan) require no minimum balance."},
        ],
        "reward_coins": 50, "reward_xp": 30, "concept": "kyc",
    },
    "deposit_withdraw": {
        "id": "deposit_withdraw", "title": "Deposit and Withdraw Money",
        "description": "Practice putting money in and taking it out safely.",
        "steps": [
            {"prompt": "You want to deposit 500 cash. What do you fill?",
             "options": ["A deposit slip with your account number and amount", "A loan form", "Nothing, just shout", "A cheque from someone else"],
             "correct": 0, "explain": "The deposit (pay-in) slip records your account number, date and amount."},
            {"prompt": "After depositing, you should:",
             "options": ["Keep the receipt / check the SMS confirmation", "Throw the receipt away", "Give receipt to a stranger", "Nothing"],
             "correct": 0, "explain": "Always verify the confirmation — it is your proof of deposit."},
            {"prompt": "At the ATM, after taking your cash you must:",
             "options": ["Collect your card and shield your PIN", "Leave the card in the machine", "Write PIN on the card", "Tell PIN to the guard"],
             "correct": 0, "explain": "Never share your PIN with anyone — not even bank staff."},
        ],
        "reward_coins": 40, "reward_xp": 25, "concept": "deposits_withdrawals",
    },
    "take_loan": {
        "id": "take_loan", "title": "Apply for a Loan",
        "description": "Understand the loan process before you ever need one.",
        "steps": [
            {"prompt": "Before applying, the FIRST question to ask yourself:",
             "options": ["Can I afford the EMI every month, even in a bad month?", "What colour is the bank?", "Can I skip repaying?", "Nothing"],
             "correct": 0, "explain": "Affordability first. An EMI you can't sustain becomes a debt trap."},
            {"prompt": "The bank asks for income proof. For a salaried person this is usually:",
             "options": ["Salary slips / bank statements", "A friend's promise", "A photo of your TV", "Nothing"],
             "correct": 0, "explain": "Banks verify you can repay — salary slips or 6-month bank statements are standard."},
            {"prompt": "The loan officer quotes '2% per month' interest. Yearly that is about:",
             "options": ["24% — quite expensive", "2% per year", "Free", "200%"],
             "correct": 0, "explain": "Monthly rates multiply: 2% x 12 = ~24% per year. Always convert to yearly."},
            {"prompt": "Before signing, you should:",
             "options": ["Read the total repayment amount, tenure, and all charges", "Sign fast without reading", "Let an agent sign for you", "Skip the boring pages"],
             "correct": 0, "explain": "The sanction letter lists total cost — processing fees, insurance, penalties. Read it all."},
        ],
        "reward_coins": 60, "reward_xp": 40, "concept": "loans_emi",
    },
}

# ---------------------------------------------------------------- fraud honeypot templates (in-app inbox only)
HONEYPOT_TEMPLATES = [
    {"sender": "VX-KBCWIN", "body": "Congratulations! You WON 25,00,000 in KBC lucky draw! Pay 5,000 processing fee to claim: http://kbc-claim-prize.xyz", "is_fraud": True},
    {"sender": "AX-BNKALRT", "body": "URGENT: Your account will be BLOCKED today. Verify PAN immediately: http://bank-kyc-update.top/verify", "is_fraud": True},
    {"sender": "JM-LOANFST", "body": "Instant loan 50,000 approved! No documents! Just share Aadhaar + OTP to receive: http://fast-cash-now.click", "is_fraud": True},
    {"sender": "VM-SBIBNK", "body": "Your A/c X4821 is credited with INR 2,000.00 on 10-07. Avl Bal: 6,540.00. If not done by you, call 1800 1234 (official).", "is_fraud": False},
    {"sender": "AD-EPFOIN", "body": "Your EPF passbook is updated for FY 2025-26. View at the official portal www.epfindia.gov.in. Do not share OTP with anyone.", "is_fraud": False},
    {"sender": "VK-INCTAX", "body": "Dear taxpayer, ITR filing due 31 July. File at incometax.gov.in. Beware of fraud refund links.", "is_fraud": False},
]

FRAUD_URL_SIGNALS = [
    ".xyz", ".top", ".click", ".buzz", ".loan", "bit.ly", "tinyurl",
    "-prize", "lucky-draw", "claim", "kyc-update", "verify-now", "fast-cash",
]
FRAUD_TEXT_SIGNALS = [
    "otp", "pin", "password", "lottery", "won", "winner", "urgent", "blocked",
    "suspended", "processing fee", "claim now", "act now", "instant loan", "guaranteed",
]

# ---------------------------------------------------------------- stocks (simulated market)
STOCK_SYMBOLS = {
    "RELCO": {"name": "Reliance Corp (sim)", "base": 2800.0},
    "TATAM": {"name": "Tata Motors (sim)", "base": 950.0},
    "INFTECH": {"name": "Infosys Tech (sim)", "base": 1850.0},
    "SBIBANK": {"name": "State Bank (sim)", "base": 810.0},
    "AIRTEL": {"name": "Bharti Airtel (sim)", "base": 1420.0},
    "ZOMEAT": {"name": "Zomeato Foods (sim)", "base": 265.0},
}

# ---------------------------------------------------------------- planner archetypes
PLAN_ARCHETYPES = {
    "conservative": {
        "title": "Slow and Steady",
        "steps": [
            "Build an emergency fund of {emergency} ({months} months of expenses) in a savings account",
            "Set aside {save_pct}% of income ({monthly}) each month, automatically if possible",
            "Once the emergency fund is full, move extra savings to a fixed/recurring deposit",
            "Review progress monthly on your FinBuddy calendar",
        ],
        "save_pct": 10, "months": 6,
    },
    "balanced": {
        "title": "Balanced Builder",
        "steps": [
            "Build a starter emergency fund of {emergency} ({months} months of expenses)",
            "Save {save_pct}% of income ({monthly}) monthly — half to savings, half to a recurring deposit",
            "Learn about low-cost index funds in your lessons before considering any market products",
            "Re-check your goal timeline every 3 months and adjust the monthly amount",
        ],
        "save_pct": 15, "months": 4,
    },
    "growth_oriented": {
        "title": "Ambitious Saver",
        "steps": [
            "Keep a lean emergency fund of {emergency} ({months} months of expenses)",
            "Save {save_pct}% of income ({monthly}) monthly toward your goal",
            "Complete the Advanced learning track and practice in the stock simulator before any real investing",
            "Track every month; if income changes, regenerate suggestions in FinBuddy",
        ],
        "save_pct": 20, "months": 3,
    },
}

PLANNER_DISCLAIMER = (
    "These are educational suggestions only, not financial advice. FinBuddy is not a "
    "SEBI-registered investment adviser. You are free to follow any plan, adapt it, or "
    "ignore it entirely. Always consult a registered professional for personal advice."
)

INCOME_BRACKET_MIDPOINTS = {
    "<10k": 8000, "10k-30k": 20000, "30k-60k": 45000, "60k-100k": 80000, ">100k": 120000,
}
