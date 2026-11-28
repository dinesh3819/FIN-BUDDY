"""Knowledge base: one grounded answer per supported intent (Banking77 + FinBuddy).

FinBuddy is an *educational* assistant: it is not connected to a real bank,
never executes transactions and never sees real account data (report §1.5 "out
of scope"). Answers therefore give general, accurate guidance and point users to
their bank's official channels for anything account-specific.

Per-intent metadata drives the failure-handling policy:
* topic: product family, used for conversation-context tracking;
* risky: an account-changing action; needs confidence >= 0.90 AND explicit
            user confirmation before the bot proceeds (report §7.4);
* urgent: a security incident; the answer leads with immediate safety steps
            and offers a human hand-off;
* slots: entities required before a useful answer is possible.
"""
from __future__ import annotations

from dataclasses import dataclass

HELPLINE = ("If money has already left your account, call the national cyber-crime helpline 1930 "
            "or report at cybercrime.gov.in as soon as possible.")


@dataclass(frozen=True)
class IntentInfo:
    label: str
    topic: str
    answer: str
    risky: bool = False
    urgent: bool = False
    slots: tuple[str, ...] = ()
    action_phrase: str = ""     # for risky intents: "close your account"


def _i(label: str, topic: str, answer: str, **kw) -> IntentInfo:
    return IntentInfo(label, topic, answer, **kw)


KB: dict[str, IntentInfo] = {
    # ------------------------------------------------------------ cards
    "activate_my_card": _i("Activate my card", "card",
        "New cards are usually activated in the bank's app (Cards → Activate) or by making a first PIN-based "
        "ATM transaction. Keep the card's PIN mailer private and never share the card number, CVV or OTP."),
    "age_limit": _i("Age limit for an account", "account",
        "Most banks let anyone aged 18+ open a regular account on their own. Minors can hold an account operated "
        "by a parent or guardian, and many banks allow self-operated accounts from age 10 with limits."),
    "apple_pay_or_google_pay": _i("Apple Pay / Google Pay", "card",
        "You can usually add your card to Apple Pay or Google Pay from the wallet app or your bank's app. If it "
        "fails, check that the card is active, the app is updated, and contactless payments are enabled on the card."),
    "atm_support": _i("ATM support", "cash",
        "Most debit cards work at any bank's ATM; your bank lists free withdrawals per month on its website. Use "
        "ATMs in well-lit places and cover the keypad when entering your PIN."),
    "automatic_top_up": _i("Automatic top-up", "top_up",
        "Auto top-up adds money automatically when your balance falls below a level you choose. It can be switched "
        "on or off in the app's top-up settings."),
    "balance_not_updated_after_bank_transfer": _i("Balance not updated after transfer", "transfer",
        "Bank transfers can take from a few minutes up to 1-2 working days depending on the method (IMPS/UPI are "
        "near-instant; NEFT runs in batches). If it has been longer, keep the transaction reference and contact your bank."),
    "balance_not_updated_after_cheque_or_cash_deposit": _i("Deposit not showing", "account",
        "Cash deposits normally show the same day; cheques take 1-3 working days to clear. Keep the deposit slip "
        "or receipt: your branch can trace the deposit with it."),
    "beneficiary_not_allowed": _i("Beneficiary not allowed", "transfer",
        "A payee can be rejected if their account details are wrong, the account is closed or frozen, or the bank's "
        "fraud checks blocked it. Re-check the account number and IFSC, then contact your bank if it still fails."),
    "cancel_transfer": _i("Cancel a transfer", "transfer",
        "Instant transfers (UPI/IMPS) usually cannot be cancelled once sent. Scheduled or pending transfers can often "
        "be cancelled in the app before they are processed. If you sent money to the wrong person, contact your bank "
        "immediately with the transaction reference.", risky=True,
        action_phrase="cancel a transfer"),
    "card_about_to_expire": _i("Card about to expire", "card",
        "Banks usually send a replacement card automatically before expiry. If it has not arrived about two weeks "
        "before the expiry date, request a replacement from the app or branch."),
    "card_acceptance": _i("Where my card is accepted", "card",
        "Cards are accepted wherever the card network (Visa, Mastercard, RuPay) logo is shown. Some merchants or "
        "countries may not accept certain networks; international use may need to be enabled first."),
    "card_arrival": _i("Card not arrived", "card",
        "Cards usually arrive within 7-10 working days. You can track the dispatch in the app or via the courier "
        "reference; if it is late, ask the bank to block the old dispatch and reissue."),
    "card_delivery_estimate": _i("Card delivery time", "card",
        "Standard card delivery is typically 7-10 working days after the request, sometimes faster in metro areas."),
    "card_linking": _i("Link a card", "card",
        "You can link an existing card from the app's Cards section by entering the card details and verifying "
        "with an OTP. Never enter card details on a link someone sends you."),
    "card_not_working": _i("Card not working", "card",
        "Check that the card is active, not expired, not blocked, and that the transaction type (online, "
        "international, contactless) is enabled in the app. A damaged chip may need a replacement card."),
    "card_payment_fee_charged": _i("Fee on card payment", "card",
        "Card fees are usually charged for international transactions, currency conversion or certain merchant "
        "categories. The bank's schedule of charges lists them; you can dispute a fee you were not told about."),
    "card_payment_not_recognised": _i("Card payment I don't recognise", "card",
        "Freeze or block the card in the app right away, then raise a dispute for the transaction with your bank. "
        "Under RBI rules, reporting unauthorised transactions within 3 days limits your liability. " + HELPLINE,
        urgent=True),
    "card_payment_wrong_exchange_rate": _i("Wrong exchange rate on card payment", "exchange",
        "Card payments abroad use the network's rate on the day the payment settles, plus a markup. If you paid in "
        "the merchant's local currency instead, the rate may differ: choose local currency to avoid dynamic conversion fees."),
    "card_swallowed": _i("ATM kept my card", "cash",
        "If an ATM retains your card, block the card in the app first, then contact the ATM's bank. Retained cards "
        "are usually destroyed for security, so request a replacement."),
    "cash_withdrawal_charge": _i("Cash withdrawal fee", "cash",
        "Banks allow a set number of free ATM withdrawals per month (often 5 at your own bank's ATMs and fewer at "
        "others); after that a per-withdrawal fee applies. Credit-card cash withdrawals also attract interest from day one."),
    "cash_withdrawal_not_recognised": _i("Cash withdrawal I don't recognise", "cash",
        "Block your card immediately in the app and raise a dispute with your bank: they can check the ATM "
        "records and CCTV. " + HELPLINE, urgent=True),
    "change_pin": _i("Change PIN", "card",
        "You can change your card PIN in the bank app or at any of your bank's ATMs using the current PIN. Choose "
        "a PIN that is not your birth year and never share it with anyone, including bank staff.", risky=True,
        action_phrase="change your card PIN"),
    "compromised_card": _i("Card compromised", "card",
        "Block the card immediately in the app or through the bank's 24x7 helpline, then request a new one. Check "
        "recent transactions and dispute any you did not make. " + HELPLINE, urgent=True),
    "contactless_not_working": _i("Contactless not working", "card",
        "Contactless (tap) payments must be enabled for the card in the app and work up to a limit per transaction "
        "(₹5,000 in India). The first payment on a new card often needs the chip and PIN."),
    "country_support": _i("Countries supported", "account",
        "Card and account support for other countries depends on your bank. Enable international usage in the app "
        "before travelling and check the bank's list of supported countries."),
    "declined_card_payment": _i("Card payment declined", "card",
        "Payments are declined for insufficient balance, an incorrect PIN or OTP, a usage type that is switched off "
        "(online/international), daily limits, or fraud checks. Check these in the app and try again."),
    "declined_cash_withdrawal": _i("Cash withdrawal declined", "cash",
        "ATM withdrawals fail because of insufficient balance, daily withdrawal limits, a wrong PIN, or the ATM "
        "running out of cash. If money was debited but not dispensed, it is usually auto-reversed within 5 working days."),
    "declined_transfer": _i("Transfer declined", "transfer",
        "Transfers are declined for insufficient balance, wrong beneficiary details, daily limits, or security checks "
        "on a newly added payee. Check the payee details and your limits in the app."),
    "direct_debit_payment_not_recognised": _i("Unknown direct debit / auto-debit", "transfer",
        "Check your active mandates (NACH/e-mandates/UPI AutoPay) in the app: you can cancel one you did not set up. "
        "Report unknown debits to your bank promptly so they can investigate.", urgent=True),
    "disposable_card_limits": _i("Disposable card limits", "card",
        "Disposable virtual cards are single-use: the card details change after one payment. Limits are set by the "
        "bank and shown when you create the card."),
    "edit_personal_details": _i("Update personal details", "account",
        "Address, phone number and e-mail can usually be updated in the app or at a branch with a valid ID and "
        "address proof. Changing the registered mobile number needs extra verification for security.", risky=True,
        action_phrase="update your personal details"),
    "exchange_charge": _i("Currency exchange charges", "exchange",
        "Currency conversion usually carries a markup of 1-3.5% over the reference rate, plus possible fixed fees. "
        "Compare the total cost, not just the rate shown."),
    "exchange_rate": _i("Exchange rate", "exchange",
        "Exchange rates change through the day. Your bank's app shows its current buy/sell rate; the rate you get "
        "includes the bank's margin over the market (RBI reference) rate."),
    "exchange_via_app": _i("Exchange currency in the app", "exchange",
        "Some apps let you hold and exchange foreign currencies in-app. Check the rate and any weekend markup "
        "before converting."),
    "extra_charge_on_statement": _i("Unexpected charge on statement", "account",
        "Look up the charge description in the bank's schedule of charges (common ones: SMS alerts, minimum-balance "
        "penalty, card annual fee). If it is not explained, raise a complaint with the bank and ask for a reversal."),
    "failed_transfer": _i("Transfer failed", "transfer",
        "If a transfer failed but money was debited, it is normally auto-reversed (UPI/IMPS within a few days as per "
        "RBI's turnaround rules). Keep the reference number and raise a complaint if it is not reversed in time."),
    "fiat_currency_support": _i("Supported currencies", "exchange",
        "Supported currencies vary by bank and app. The app's currency or forex section lists what you can hold, send or spend."),
    "get_disposable_virtual_card": _i("Get a disposable virtual card", "card",
        "If your bank offers them, disposable virtual cards are created in the app's Cards section and are useful "
        "for one-off online payments."),
    "get_physical_card": _i("Get a physical card", "card",
        "A physical debit card can be requested in the app or at the branch; it is usually delivered in 7-10 working days."),
    "getting_spare_card": _i("Get an additional card", "card",
        "Many banks allow add-on cards for family members, requested in the app or branch. The primary account holder "
        "is responsible for all spending on add-on cards."),
    "getting_virtual_card": _i("Get a virtual card", "card",
        "Virtual cards are created instantly in the bank's app and work for online payments. You can lock or delete "
        "them at any time."),
    "lost_or_stolen_card": _i("Lost or stolen card", "card",
        "Block (freeze) the card straight away in the bank app or via the 24x7 helpline, then order a replacement. "
        "Check recent transactions and dispute any you did not make. " + HELPLINE, urgent=True),
    "lost_or_stolen_phone": _i("Lost or stolen phone", "account",
        "Call your mobile operator to block the SIM, ask your bank to block mobile/UPI banking, and change your "
        "banking passwords from another device. " + HELPLINE, urgent=True),
    "order_physical_card": _i("Order a physical card", "card",
        "You can order a physical card from the app's Cards section or at a branch. Confirm the delivery address before ordering."),
    "passcode_forgotten": _i("Forgot app passcode", "account",
        "Use 'Forgot passcode/MPIN' on the app's login screen; you will be verified with your registered mobile "
        "number and card or account details. The bank will never call you to ask for it."),
    "pending_card_payment": _i("Card payment pending", "card",
        "Card payments stay 'pending' until the merchant completes them, usually within a few days. If the merchant "
        "never completes it, the hold is released automatically."),
    "pending_cash_withdrawal": _i("Cash withdrawal pending", "cash",
        "A withdrawal can show as pending until the ATM network settles it, normally within 1-2 working days."),
    "pending_top_up": _i("Top-up pending", "top_up",
        "Top-ups can stay pending while the payment provider confirms them. Card top-ups are usually instant; "
        "bank-transfer top-ups can take up to one working day."),
    "pending_transfer": _i("Transfer pending", "transfer",
        "NEFT transfers settle in half-hourly batches; RTGS and IMPS/UPI are near real time. A transfer can stay "
        "pending during bank holidays or system maintenance."),
    "pin_blocked": _i("PIN blocked", "card",
        "A PIN is blocked after several wrong attempts. It usually unblocks after 24 hours, or you can reset it "
        "in the app or at your bank's ATM."),
    "receiving_money": _i("Receiving money", "transfer",
        "To receive money, share your account number + IFSC or your UPI ID. You never need to enter a UPI PIN or "
        "scan a QR code to *receive* money: that is a common scam."),
    "Refund_not_showing_up": _i("Refund not showing", "card",
        "Merchant refunds to cards usually take 5-10 working days. If it is longer, ask the merchant for the refund "
        "reference (ARN) and share it with your bank."),
    "request_refund": _i("Request a refund", "card",
        "Ask the merchant for the refund first. If the merchant does not respond, you can raise a chargeback dispute "
        "with your bank within the card network's time limit.", risky=True,
        action_phrase="request a refund"),
    "reverted_card_payment?": _i("Card payment reverted", "card",
        "A payment is reverted when the merchant cancels it or it fails to settle; the money returns to your account, "
        "usually within a few working days."),
    "supported_cards_and_currencies": _i("Supported cards and currencies", "card",
        "Most apps accept Visa, Mastercard and RuPay debit cards for adding money. The app's help section lists the "
        "currencies supported."),
    "terminate_account": _i("Close my account", "account",
        "To close an account, clear any dues, move your balance out, cancel linked mandates and submit a closure "
        "request in the app or branch. Some banks charge a fee for closing within the first year.", risky=True,
        action_phrase="close your account"),
    "top_up_by_bank_transfer_charge": _i("Fee for top-up by bank transfer", "top_up",
        "Top-ups by bank transfer are usually free; check the app's fee page for your account type."),
    "top_up_by_card_charge": _i("Fee for top-up by card", "top_up",
        "Some providers charge a small percentage for card top-ups, especially credit cards. The fee is shown before you confirm."),
    "top_up_by_cash_or_cheque": _i("Top-up with cash or cheque", "top_up",
        "Cash and cheque deposits are made at a branch or a cash-deposit machine; cheques take 1-3 working days to clear."),
    "top_up_failed": _i("Top-up failed", "top_up",
        "Top-ups fail because of card limits, failed OTP verification or a card that does not support the provider. "
        "Any amount debited for a failed top-up is reversed automatically."),
    "top_up_limits": _i("Top-up limits", "top_up",
        "Wallet and prepaid accounts have RBI limits that depend on your KYC level; full KYC raises the limits."),
    "top_up_reverted": _i("Top-up reverted", "top_up",
        "A top-up can be reverted if the payment could not be verified; the money returns to the source account."),
    "topping_up_by_card": _i("Top up with a card", "top_up",
        "Add money in the app by choosing 'Add money / Top up' and paying with a debit card, confirming with the OTP."),
    "transaction_charged_twice": _i("Charged twice", "card",
        "A duplicate charge is often a temporary authorisation hold that drops off in a few days. If both amounts "
        "settle, raise a dispute with your bank and share both transaction references."),
    "transfer_fee_charged": _i("Transfer fee", "transfer",
        "UPI and NEFT are free for savings accounts in India; IMPS and RTGS may carry small charges. International "
        "transfers have fees and exchange markups."),
    "transfer_into_account": _i("Transfer into my account", "transfer",
        "Money can be added by bank transfer to your account number + IFSC, by UPI to your UPI ID, or by cash/cheque deposit."),
    "transfer_not_received_by_recipient": _i("Recipient did not get the transfer", "transfer",
        "Confirm the beneficiary details and the transaction status in the app. If it shows successful, share the UTR/"
        "reference number with the recipient so their bank can trace it."),
    "transfer_timing": _i("How long transfers take", "transfer",
        "UPI and IMPS are near-instant 24x7, NEFT settles in half-hourly batches, and RTGS (₹2 lakh+) is real time. "
        "International transfers take 1-5 working days."),
    "unable_to_verify_identity": _i("Can't verify identity", "identity",
        "Identity checks fail for blurred photos, mismatched names between documents, or expired IDs. Retry with clear "
        "photos in good light, or complete KYC at a branch."),
    "verify_my_identity": _i("Verify my identity", "identity",
        "KYC needs an officially valid document (Aadhaar, passport, voter ID or driving licence) plus PAN for most "
        "accounts. Many banks offer video KYC from home."),
    "verify_source_of_funds": _i("Verify source of funds", "identity",
        "For large or unusual deposits banks may ask for proof of where the money came from: such as salary slips, "
        "a sale deed or business invoices. This is a legal anti-money-laundering requirement."),
    "verify_top_up": _i("Verify a top-up", "top_up",
        "Some top-ups need extra verification (for example a code on your card statement) to confirm you own the card."),
    "virtual_card_not_working": _i("Virtual card not working", "card",
        "Check that the virtual card is active, not frozen, has online payments enabled and that the merchant accepts it. "
        "Disposable cards stop working after one use."),
    "visa_or_mastercard": _i("Visa or Mastercard", "card",
        "The card network is printed on the card. Visa, Mastercard and RuPay are all widely accepted in India; RuPay "
        "also works with UPI for credit cards."),
    "why_verify_identity": _i("Why identity verification is needed", "identity",
        "Banks must verify identity (KYC) under RBI and anti-money-laundering rules. It protects you from someone "
        "opening an account in your name."),
    "wrong_amount_of_cash_received": _i("ATM gave the wrong amount", "cash",
        "If the ATM dispensed less than debited, report it to your bank with the ATM location and time. RBI requires "
        "failed ATM transactions to be resolved within 5 working days, with compensation for delays."),
    "wrong_exchange_rate_for_cash_withdrawal": _i("Wrong exchange rate on ATM withdrawal", "exchange",
        "Overseas ATM withdrawals use the network rate plus your bank's markup, and the ATM owner may add a fee. "
        "Decline the ATM's own conversion offer to avoid a worse rate."),

    # ------------------------------------------------------------ FinBuddy extension
    "check_balance": _i("Check balance", "account",
        "You can check your balance in the bank's app or net banking, by a missed call or SMS to your bank's balance "
        "number, through any UPI app, at an ATM, or by updating your passbook. FinBuddy cannot see your real account."),
    "loan_information": _i("Loans", "loan",
        "Banks look at income, existing EMIs (keep total EMIs under ~40% of income), credit score and documents "
        "(ID, address, income proof). Compare the total cost, interest plus processing fees, across lenders, and "
        "prefer RBI-regulated banks or NBFCs over unknown loan apps."),
    "loan_interest_rate": _i("Loan interest rates", "loan",
        "Rates depend on the loan type and your credit profile. Typical ranges in India: home loans 8-10%, car loans "
        "8.5-12%, education loans 8-13%, gold loans 9-18%, personal loans 10.5-24% per year. Always compare the APR, "
        "which includes fees.", slots=("loan_type",)),
    "emi_calculation": _i("EMI calculation", "loan",
        "EMI = P × r × (1+r)^n / ((1+r)^n − 1), where P is the loan amount, r the monthly interest rate (annual "
        "rate ÷ 12 ÷ 100) and n the number of months. A longer tenure lowers the EMI but raises the total interest paid.",
        slots=("amount", "rate", "tenure")),
    "savings_interest": _i("Savings & interest", "savings",
        "Savings accounts in India typically pay 2.5-4% a year (some small-finance banks pay more), calculated on the "
        "daily balance and credited quarterly. Compound interest earns interest on past interest, so saving early and "
        "regularly matters more than saving large amounts later."),
    "fixed_deposit": _i("Fixed deposits", "fd",
        "A fixed deposit locks money for a chosen period at a fixed rate (commonly 6-7.5% a year; seniors get ~0.5% "
        "more). Deposits up to ₹5 lakh per bank are insured by DICGC. Breaking an FD early usually costs a ~1% penalty."),
    "budgeting_help": _i("Budgeting", "budget",
        "A simple start is the 50-30-20 rule: about 50% of income for needs, 30% for wants and 20% for savings or "
        "debt repayment. With irregular income, budget on your lowest typical month and save the surplus in good months."),
    "credit_score": _i("Credit score", "credit",
        "A credit (CIBIL) score runs from 300 to 900; 750+ is considered good. Pay every EMI and card bill on time, "
        "keep card usage under ~30% of the limit, and avoid many loan applications at once. Checking your own score does not lower it."),
    "insurance_basics": _i("Insurance", "insurance",
        "Insurance protects against large losses; it is not an investment. Pure term life cover is the cheapest life "
        "insurance, and government schemes like PMJJBY (₹436/yr life cover) and PMSBY (₹20/yr accident cover) suit low incomes."),
    "investment_basics": _i("Investing basics", "investment",
        "Investing grows money faster than inflation over the long term but carries risk. Diversify, invest regularly "
        "(e.g. SIPs), keep an emergency fund first, and avoid anything promising guaranteed high returns. FinBuddy "
        "explains concepts but does not recommend specific stocks or funds."),
    "fraud_awareness": _i("Fraud safety", "fraud",
        "Banks never ask for your OTP, PIN, CVV or password, and you never need a PIN to *receive* money. Do not click "
        "links in unexpected SMS, do not install screen-sharing apps on a caller's request, and verify phone numbers "
        "on the bank's official website. " + HELPLINE, urgent=True),
    "open_account": _i("Open a bank account", "account",
        "You need one ID and address proof (Aadhaar works for both) and usually PAN. A zero-balance BSBD or Jan Dhan "
        "account has no minimum balance requirement, and many banks open accounts online with video KYC."),
    "greeting": _i("Greeting", "meta",
        "Hello! I'm FinBuddy. I can help with bank accounts, cards, transfers, loans, savings, budgeting and fraud "
        "safety. What would you like to know?"),
    "thanks_goodbye": _i("Thanks / goodbye", "meta",
        "You're welcome! Stay safe with your money, and remember, a bank will never ask for your OTP or PIN."),
    "human_agent_request": _i("Talk to a human", "meta",
        "I'll connect you with a human mentor who can look at this with you."),
    "out_of_domain": _i("Out of scope", "meta",
        "I can only help with banking and money topics: accounts, cards, transfers, loans, savings, budgeting and fraud safety."),
}

TOPIC_LABELS = {
    "card": "cards", "cash": "ATM / cash", "transfer": "transfers", "top_up": "top-ups", "account": "your account",
    "identity": "identity verification", "exchange": "currency exchange", "loan": "loans", "savings": "savings",
    "fd": "fixed deposits", "budget": "budgeting", "credit": "credit score", "insurance": "insurance",
    "investment": "investing", "fraud": "fraud safety", "meta": "general",
}

# Generic words that are ambiguous unless a product word appears with them.
# Each option is (label shown to the user, intent it resolves to).
AMBIGUOUS_TERMS: dict[str, dict] = {
    "interest": {
        "resolvers": r"\b(loans?|emi|home|car|personal|education|gold|savings?|fd|fixed deposit|deposit|rd|"
                     r"recurring|credit|ppf|compound|simple|repo)\b",
        "question": "Which interest do you mean?",
        "options": [("Loan interest rates", "loan_interest_rate"),
                    ("Savings account interest", "savings_interest"),
                    ("Fixed deposit interest", "fixed_deposit")],
    },
    "charges": {
        "resolvers": r"\b(atm|withdraw\w*|transfer\w*|neft|imps|rtgs|upi|card|exchange|top.?up|statement|"
                     r"loan|fd|sms|cash|payment)\b",
        "question": "Which charges are you asking about?",
        "options": [("ATM withdrawal charges", "cash_withdrawal_charge"),
                    ("Transfer fees", "transfer_fee_charged"),
                    ("Card payment fees", "card_payment_fee_charged"),
                    ("Unexpected charge on my statement", "extra_charge_on_statement")],
    },
}

SMALL_TALK = {"greeting", "thanks_goodbye"}


def info(intent: str) -> IntentInfo | None:
    return KB.get(intent)


def label(intent: str) -> str:
    entry = KB.get(intent)
    return entry.label if entry else intent.replace("_", " ").strip("?").capitalize()
