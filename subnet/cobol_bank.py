"""
Jireh Subnet — COBOL Snippet Library

Validators sample from this bank to generate scoring tasks.
Each entry defines the code, task type, and a short description
used in logging. Ground truth is generated at runtime via LLM.
"""

COBOL_SAMPLES = [
    {
        "id": "payroll-001",
        "task_type": "extract_rules",
        "description": "Payroll overtime calculation",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. PAYROLL-CALC.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-HOURS-WORKED     PIC 9(3)V99.
       01  WS-HOURLY-RATE      PIC 9(5)V99.
       01  WS-REGULAR-PAY      PIC 9(7)V99.
       01  WS-OVERTIME-PAY     PIC 9(7)V99.
       01  WS-TOTAL-PAY        PIC 9(7)V99.
       01  WS-OVERTIME-RATE    PIC 9(5)V99.
       PROCEDURE DIVISION.
       CALCULATE-PAY.
           IF WS-HOURS-WORKED > 40
               COMPUTE WS-REGULAR-PAY = 40 * WS-HOURLY-RATE
               COMPUTE WS-OVERTIME-RATE = WS-HOURLY-RATE * 1.5
               COMPUTE WS-OVERTIME-PAY =
                   (WS-HOURS-WORKED - 40) * WS-OVERTIME-RATE
           ELSE
               COMPUTE WS-REGULAR-PAY =
                   WS-HOURS-WORKED * WS-HOURLY-RATE
               MOVE ZEROS TO WS-OVERTIME-PAY
           END-IF
           COMPUTE WS-TOTAL-PAY =
               WS-REGULAR-PAY + WS-OVERTIME-PAY
           STOP RUN.""",
    },
    {
        "id": "account-001",
        "task_type": "extract_rules",
        "description": "Bank account withdrawal validation with overdraft",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. ACCT-VALIDATE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-ACCOUNT-BALANCE   PIC S9(9)V99.
       01  WS-WITHDRAWAL-AMT    PIC 9(7)V99.
       01  WS-MINIMUM-BALANCE   PIC 9(5)V99 VALUE 100.00.
       01  WS-OVERDRAFT-LIMIT   PIC 9(5)V99 VALUE 500.00.
       01  WS-OVERDRAFT-FEE     PIC 9(5)V99 VALUE 35.00.
       01  WS-RESULT-CODE       PIC 9(2).
           88  APPROVED         VALUE 00.
           88  OVERDRAFT-USED   VALUE 02.
           88  DENIED           VALUE 03.
       PROCEDURE DIVISION.
       VALIDATE-WITHDRAWAL.
           IF WS-ACCOUNT-BALANCE >= WS-WITHDRAWAL-AMT +
               WS-MINIMUM-BALANCE
               MOVE 00 TO WS-RESULT-CODE
           ELSE IF WS-ACCOUNT-BALANCE - WS-WITHDRAWAL-AMT >=
               -WS-OVERDRAFT-LIMIT
               SUBTRACT WS-WITHDRAWAL-AMT FROM WS-ACCOUNT-BALANCE
               SUBTRACT WS-OVERDRAFT-FEE FROM WS-ACCOUNT-BALANCE
               MOVE 02 TO WS-RESULT-CODE
           ELSE
               MOVE 03 TO WS-RESULT-CODE
           END-IF
           STOP RUN.""",
    },
    {
        "id": "inventory-001",
        "task_type": "summarize_procedure",
        "description": "Inventory reorder flag scan",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. INV-REORDER.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-ITEM-TABLE.
           05  WS-ITEM OCCURS 100 TIMES INDEXED BY WS-IDX.
               10  WS-ITEM-ID       PIC X(10).
               10  WS-QUANTITY      PIC 9(6).
               10  WS-REORDER-POINT PIC 9(6).
               10  WS-REORDER-FLAG  PIC X VALUE 'N'.
       01  WS-ITEM-COUNT       PIC 9(3).
       01  WS-REORDER-COUNT    PIC 9(3) VALUE ZEROS.
       PROCEDURE DIVISION.
       PROCESS-INVENTORY.
           PERFORM VARYING WS-IDX FROM 1 BY 1
               UNTIL WS-IDX > WS-ITEM-COUNT
               IF WS-QUANTITY (WS-IDX) <= WS-REORDER-POINT (WS-IDX)
                   MOVE 'Y' TO WS-REORDER-FLAG (WS-IDX)
                   ADD 1 TO WS-REORDER-COUNT
               ELSE
                   MOVE 'N' TO WS-REORDER-FLAG (WS-IDX)
               END-IF
           END-PERFORM
           STOP RUN.""",
    },
    {
        "id": "tax-001",
        "task_type": "extract_rules",
        "description": "Federal income tax bracket calculation",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TAX-CALC.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-GROSS-INCOME     PIC 9(9)V99.
       01  WS-FILING-STATUS    PIC X(1).
           88  SINGLE          VALUE 'S'.
           88  MARRIED-JOINT   VALUE 'M'.
           88  HEAD-HOUSEHOLD  VALUE 'H'.
       01  WS-TAX-DUE          PIC 9(9)V99.
       01  WS-TAXABLE-INCOME   PIC 9(9)V99.
       01  WS-STANDARD-DED     PIC 9(6)V99.
       PROCEDURE DIVISION.
       COMPUTE-TAX.
           EVALUATE TRUE
               WHEN SINGLE
                   MOVE 13850.00 TO WS-STANDARD-DED
               WHEN MARRIED-JOINT
                   MOVE 27700.00 TO WS-STANDARD-DED
               WHEN HEAD-HOUSEHOLD
                   MOVE 20800.00 TO WS-STANDARD-DED
               WHEN OTHER
                   MOVE 13850.00 TO WS-STANDARD-DED
           END-EVALUATE
           SUBTRACT WS-STANDARD-DED FROM WS-GROSS-INCOME
               GIVING WS-TAXABLE-INCOME
           IF WS-TAXABLE-INCOME < 0
               MOVE ZEROS TO WS-TAXABLE-INCOME
           END-IF
           EVALUATE TRUE
               WHEN WS-TAXABLE-INCOME <= 11000
                   COMPUTE WS-TAX-DUE = WS-TAXABLE-INCOME * 0.10
               WHEN WS-TAXABLE-INCOME <= 44725
                   COMPUTE WS-TAX-DUE = 1100 +
                       (WS-TAXABLE-INCOME - 11000) * 0.12
               WHEN WS-TAXABLE-INCOME <= 95375
                   COMPUTE WS-TAX-DUE = 5147 +
                       (WS-TAXABLE-INCOME - 44725) * 0.22
               WHEN OTHER
                   COMPUTE WS-TAX-DUE = 16290 +
                       (WS-TAXABLE-INCOME - 95375) * 0.24
           END-EVALUATE
           STOP RUN.""",
    },
    {
        "id": "credit-001",
        "task_type": "identify_variables",
        "description": "Customer credit risk scoring data division",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. CREDIT-SCORE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-CUSTOMER-RECORD.
           05  WS-CUST-ID          PIC X(12).
           05  WS-CREDIT-SCORE     PIC 9(3).
           05  WS-PAYMENT-HISTORY  PIC 9(2).
           05  WS-DEBT-RATIO       PIC 9(3)V99.
           05  WS-YEARS-EMPLOYED   PIC 9(2).
           05  WS-ANNUAL-INCOME    PIC 9(8)V99.
           05  WS-OPEN-ACCOUNTS    PIC 9(2).
           05  WS-DELINQUENCIES    PIC 9(2).
       01  WS-LOAN-LIMIT           PIC 9(8)V99.
       01  WS-RISK-LEVEL           PIC X(6).
           88  LOW-RISK            VALUE 'LOW   '.
           88  MEDIUM-RISK         VALUE 'MEDIUM'.
           88  HIGH-RISK           VALUE 'HIGH  '.
       PROCEDURE DIVISION.
       EVALUATE-CREDIT.
           EVALUATE TRUE
               WHEN WS-CREDIT-SCORE >= 750 AND
                    WS-DEBT-RATIO < 30
                   MOVE 'LOW   ' TO WS-RISK-LEVEL
                   COMPUTE WS-LOAN-LIMIT = WS-ANNUAL-INCOME * 3.5
               WHEN WS-CREDIT-SCORE >= 650 AND
                    WS-DEBT-RATIO < 45
                   MOVE 'MEDIUM' TO WS-RISK-LEVEL
                   COMPUTE WS-LOAN-LIMIT = WS-ANNUAL-INCOME * 2.0
               WHEN OTHER
                   MOVE 'HIGH  ' TO WS-RISK-LEVEL
                   COMPUTE WS-LOAN-LIMIT = WS-ANNUAL-INCOME * 0.5
           END-EVALUATE
           STOP RUN.""",
    },
    {
        "id": "insurance-001",
        "task_type": "extract_rules",
        "description": "Auto insurance premium surcharge and discount logic",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. INS-PREMIUM.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-DRIVER-AGE        PIC 9(3).
       01  WS-VIOLATIONS        PIC 9(2).
       01  WS-ACCIDENTS         PIC 9(2).
       01  WS-BASE-PREMIUM      PIC 9(6)V99.
       01  WS-FINAL-PREMIUM     PIC 9(6)V99.
       01  WS-SURCHARGE         PIC 9(5)V99 VALUE ZEROS.
       01  WS-DISCOUNT          PIC 9(5)V99 VALUE ZEROS.
       PROCEDURE DIVISION.
       CALCULATE-PREMIUM.
           MOVE 1200.00 TO WS-BASE-PREMIUM
           IF WS-DRIVER-AGE < 25
               ADD 400.00 TO WS-SURCHARGE
           ELSE IF WS-DRIVER-AGE > 70
               ADD 250.00 TO WS-SURCHARGE
           ELSE
               ADD 100.00 TO WS-DISCOUNT
           END-IF
           COMPUTE WS-SURCHARGE = WS-SURCHARGE +
               WS-VIOLATIONS * 150.00 +
               WS-ACCIDENTS * 300.00
           COMPUTE WS-FINAL-PREMIUM =
               WS-BASE-PREMIUM + WS-SURCHARGE - WS-DISCOUNT
           IF WS-FINAL-PREMIUM < 500.00
               MOVE 500.00 TO WS-FINAL-PREMIUM
           END-IF
           STOP RUN.""",
    },
    {
        "id": "pension-001",
        "task_type": "extract_rules",
        "description": "Pension eligibility and benefit calculation",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. PENSION-CALC.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-EMPLOYEE-AGE      PIC 9(3).
       01  WS-YEARS-SERVICE     PIC 9(2).
       01  WS-FINAL-SALARY      PIC 9(7)V99.
       01  WS-BENEFIT-PCT       PIC 9(3)V99.
       01  WS-MONTHLY-BENEFIT   PIC 9(7)V99.
       01  WS-ELIGIBLE          PIC X VALUE 'N'.
       01  WS-EARLY-PENALTY     PIC 9(3)V99 VALUE ZEROS.
       PROCEDURE DIVISION.
       CALC-PENSION.
           MOVE 'N' TO WS-ELIGIBLE
           IF WS-YEARS-SERVICE >= 30 OR
              (WS-EMPLOYEE-AGE >= 65 AND WS-YEARS-SERVICE >= 10)
               MOVE 'Y' TO WS-ELIGIBLE
           ELSE IF WS-EMPLOYEE-AGE >= 55 AND WS-YEARS-SERVICE >= 15
               MOVE 'Y' TO WS-ELIGIBLE
               MOVE 5.00 TO WS-EARLY-PENALTY
           END-IF
           IF WS-ELIGIBLE = 'Y'
               COMPUTE WS-BENEFIT-PCT =
                   WS-YEARS-SERVICE * 1.5 - WS-EARLY-PENALTY
               IF WS-BENEFIT-PCT > 75.00
                   MOVE 75.00 TO WS-BENEFIT-PCT
               END-IF
               COMPUTE WS-MONTHLY-BENEFIT =
                   (WS-FINAL-SALARY / 12) * (WS-BENEFIT-PCT / 100)
           END-IF
           STOP RUN.""",
    },
    {
        "id": "loan-001",
        "task_type": "summarize_procedure",
        "description": "Loan amortization schedule generation",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOAN-AMORT.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-PRINCIPAL         PIC 9(9)V99.
       01  WS-ANNUAL-RATE       PIC 9(3)V99.
       01  WS-MONTHLY-RATE      PIC 9(3)V9(6).
       01  WS-TERM-MONTHS       PIC 9(3).
       01  WS-MONTHLY-PAYMENT   PIC 9(7)V99.
       01  WS-BALANCE           PIC 9(9)V99.
       01  WS-INTEREST-PAID     PIC 9(7)V99.
       01  WS-PRINCIPAL-PAID    PIC 9(7)V99.
       01  WS-MONTH-CTR         PIC 9(3).
       01  WS-TOTAL-INTEREST    PIC 9(9)V99 VALUE ZEROS.
       PROCEDURE DIVISION.
       AMORTIZE.
           COMPUTE WS-MONTHLY-RATE = WS-ANNUAL-RATE / 1200
           COMPUTE WS-MONTHLY-PAYMENT =
               WS-PRINCIPAL * WS-MONTHLY-RATE /
               (1 - (1 + WS-MONTHLY-RATE) ** (-WS-TERM-MONTHS))
           MOVE WS-PRINCIPAL TO WS-BALANCE
           PERFORM VARYING WS-MONTH-CTR FROM 1 BY 1
               UNTIL WS-MONTH-CTR > WS-TERM-MONTHS
               COMPUTE WS-INTEREST-PAID =
                   WS-BALANCE * WS-MONTHLY-RATE
               COMPUTE WS-PRINCIPAL-PAID =
                   WS-MONTHLY-PAYMENT - WS-INTEREST-PAID
               SUBTRACT WS-PRINCIPAL-PAID FROM WS-BALANCE
               ADD WS-INTEREST-PAID TO WS-TOTAL-INTEREST
           END-PERFORM
           STOP RUN.""",
    },
    {
        "id": "fraud-001",
        "task_type": "extract_rules",
        "description": "Transaction fraud detection flag logic",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. FRAUD-CHECK.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-TXN-AMOUNT        PIC 9(9)V99.
       01  WS-TXN-COUNTRY       PIC X(3).
       01  WS-ACCOUNT-AGE-DAYS  PIC 9(5).
       01  WS-PREV-TXN-COUNT    PIC 9(4).
       01  WS-VELOCITY-24H      PIC 9(4).
       01  WS-FRAUD-SCORE       PIC 9(3) VALUE ZEROS.
       01  WS-REVIEW-FLAG       PIC X VALUE 'N'.
       01  WS-HIGH-RISK-CTRY    PIC X VALUE 'N'.
       PROCEDURE DIVISION.
       SCORE-FRAUD.
           IF WS-TXN-COUNTRY = 'IRN' OR 'PRK' OR 'CUB'
               MOVE 'Y' TO WS-HIGH-RISK-CTRY
               ADD 40 TO WS-FRAUD-SCORE
           END-IF
           IF WS-TXN-AMOUNT > 10000
               ADD 20 TO WS-FRAUD-SCORE
           END-IF
           IF WS-ACCOUNT-AGE-DAYS < 30
               ADD 25 TO WS-FRAUD-SCORE
           END-IF
           IF WS-VELOCITY-24H > 5
               ADD 15 TO WS-FRAUD-SCORE
           END-IF
           IF WS-FRAUD-SCORE >= 50 OR WS-HIGH-RISK-CTRY = 'Y'
               MOVE 'Y' TO WS-REVIEW-FLAG
           END-IF
           STOP RUN.""",
    },
    {
        "id": "benefits-001",
        "task_type": "identify_variables",
        "description": "Employee benefits enrollment data structure",
        "code_snippet": """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. BENEFITS-ENR.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-EMPLOYEE.
           05  WS-EMP-ID           PIC X(8).
           05  WS-EMP-STATUS       PIC X(1).
               88  FULL-TIME       VALUE 'F'.
               88  PART-TIME       VALUE 'P'.
               88  CONTRACT        VALUE 'C'.
           05  WS-WEEKLY-HOURS     PIC 9(2).
           05  WS-HIRE-DATE        PIC 9(8).
           05  WS-DEPENDENTS       PIC 9(2).
       01  WS-BENEFITS.
           05  WS-HEALTH-TIER      PIC X(1).
               88  INDIVIDUAL      VALUE 'I'.
               88  FAMILY          VALUE 'F'.
           05  WS-HEALTH-PREMIUM   PIC 9(5)V99.
           05  WS-DENTAL-ENROLLED  PIC X VALUE 'N'.
           05  WS-DENTAL-PREMIUM   PIC 9(4)V99.
           05  WS-401K-PCT         PIC 9(2)V99.
           05  WS-EMPLOYER-MATCH   PIC 9(2)V99.
           05  WS-LIFE-COVERAGE    PIC 9(8)V99.
       01  WS-TOTAL-DEDUCTION      PIC 9(6)V99.
       PROCEDURE DIVISION.
       ENROLL-BENEFITS.
           EVALUATE TRUE
               WHEN FULL-TIME AND WS-DEPENDENTS > 0
                   MOVE 'F' TO WS-HEALTH-TIER
                   MOVE 625.00 TO WS-HEALTH-PREMIUM
               WHEN FULL-TIME
                   MOVE 'I' TO WS-HEALTH-TIER
                   MOVE 285.00 TO WS-HEALTH-PREMIUM
               WHEN OTHER
                   MOVE ZEROS TO WS-HEALTH-PREMIUM
           END-EVALUATE
           STOP RUN.""",
    },
]


def get_random_sample() -> dict:
    import random
    return random.choice(COBOL_SAMPLES)


def get_by_id(sample_id: str) -> dict:
    return next((s for s in COBOL_SAMPLES if s["id"] == sample_id), None)
