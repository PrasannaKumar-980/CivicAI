from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GovernmentScheme, SchemeUpdateHistory

DEFAULT_GOVERNMENT_SCHEMES: tuple[dict, ...] = (
    {
        "name": "YSR Rythu Bharosa - PM Kisan",
        "category": "Agriculture",
        "description": (
            "Direct investment support of Rs. 13,500 per year to eligible farmer "
            "families for crop input costs, seeds, fertilizers, and farm welfare."
        ),
        "eligibility_criteria": (
            "Small, marginal, and tenant farmer families cultivating agricultural "
            "land in Andhra Pradesh with valid land or CCRC records."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Pattadar Passbook or CCRC Card",
            "Bank Passbook linked with Aadhaar",
            "Ration / Rice Card",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 300000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Verify land details at the Village Secretariat (Grama Sachivalayam) "
            "or Rythu Bharosa Kendra (RBK) with biometric e-KYC."
        ),
        "source_url": "https://ysrrythubharosa.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Dr. YSR Aarogyasri Health Care Trust",
        "category": "Health",
        "description": (
            "Cashless secondary and tertiary medical treatment coverage up to "
            "Rs. 25 lakh per family per year at empanelled network hospitals."
        ),
        "eligibility_criteria": (
            "Families holding a valid White Ration / Rice Card with annual "
            "family income up to Rs. 5,00,000 in Andhra Pradesh."
        ),
        "required_documents": [
            "Aarogyasri Health Card",
            "White Ration / Rice Card",
            "Aadhaar Card",
            "Income Certificate",
        ],
        "eligibility_rules": {
            "max_annual_income": 500000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Visit any empanelled hospital Aarogyasri Mithra helpdesk or "
            "apply via Grama/Ward Sachivalayam for health card enrolment."
        ),
        "source_url": "https://www.ysraarogyasri.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Jagananna Amma Vodi / Thalliki Vandanam",
        "category": "Education",
        "description": (
            "Annual financial assistance to mothers or guardians to support "
            "school education for children studying in Classes 1 to 12."
        ),
        "eligibility_criteria": (
            "Mothers or recognized guardians below the poverty line whose "
            "children maintain at least 75% school or junior college attendance."
        ),
        "required_documents": [
            "Mother Aadhaar Card",
            "Student School / College Bonafide & Attendance Record",
            "White Ration / Rice Card",
            "Bank Account Details",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 120000,
            "allowed_states": ["Andhra Pradesh"],
            "allowed_genders": ["Female"],
        },
        "application_procedure": (
            "Submit student and mother details through the school headmaster "
            "and complete e-KYC at the Grama/Ward Sachivalayam."
        ),
        "source_url": "https://jaganannaammavodi.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Jagananna Vidya Deevena (RTF)",
        "category": "Education",
        "description": (
            "Full tuition fee reimbursement credited directly to mothers' bank "
            "accounts for students pursuing ITI, Polytechnic, Degree, or PG courses."
        ),
        "eligibility_criteria": (
            "Students from families with annual income below Rs. 2,50,000 "
            "enrolled in eligible post-matric courses with 75% attendance."
        ),
        "required_documents": [
            "Student & Mother Aadhaar Cards",
            "Income Certificate / Rice Card",
            "College Admission & Fee Receipt",
            "Caste Certificate (if applicable)",
        ],
        "eligibility_rules": {
            "min_age": 16,
            "max_age": 35,
            "max_annual_income": 250000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Apply on the Jnanabhumi portal through the college administration "
            "and authenticate biometrics at the Sachivalayam."
        ),
        "source_url": "https://jnanabhumi.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "NTR Bharosa Social Security Pension",
        "category": "Senior Citizens",
        "description": (
            "Monthly social security pension providing Rs. 4,000 for senior citizens, "
            "widows, weavers, and Rs. 6,000 to Rs. 15,000 for differently abled citizens."
        ),
        "eligibility_criteria": (
            "BPL families in Andhra Pradesh; senior citizens aged 60+, widows, "
            "single women, or persons with 40%+ certified disability."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Age Proof / SADAREM Disability Certificate",
            "White Ration / Rice Card",
            "Income Certificate",
        ],
        "eligibility_rules": {
            "min_age": 60,
            "max_annual_income": 120000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Submit pension application through the Grama/Ward Sachivalayam "
            "Digital Assistant with volunteer/welfare verification."
        ),
        "source_url": "https://sspensions.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "YSR Housing / PMAY-G Rural & Urban Housing",
        "category": "Housing",
        "description": (
            "Financial and site-allotment assistance for constructing permanent "
            "pucca houses for homeless and economically weaker families."
        ),
        "eligibility_criteria": (
            "Houseless families or families living in kutcha dwellings with "
            "annual household income within EWS/LIG limits."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Ration / Rice Card",
            "Income Certificate",
            "Bank Passbook & House Site Patta",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 300000,
            "allowed_states": ["Andhra Pradesh", "Telangana", "All India"],
        },
        "application_procedure": (
            "Apply via Ward/Grama Sachivalayam Housing Department or the "
            "official PMAY portal for beneficiary verification."
        ),
        "source_url": "https://pmaymis.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "YSR Kapu Nestham / Women Welfare Support",
        "category": "Women & Child",
        "description": (
            "Annual financial assistance of Rs. 15,000 to eligible women aged "
            "45 to 60 years for livelihood stability and self-employment."
        ),
        "eligibility_criteria": (
            "Women residents aged 45 to 60 years from eligible economically "
            "weaker households meeting land and income thresholds."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Caste / Community Certificate",
            "Income / White Rice Card",
            "Bank Passbook",
        ],
        "eligibility_rules": {
            "min_age": 45,
            "max_age": 60,
            "max_annual_income": 120000,
            "allowed_states": ["Andhra Pradesh"],
            "allowed_genders": ["Female"],
        },
        "application_procedure": (
            "Apply at the nearest Grama or Ward Sachivalayam with supporting "
            "community, age, and bank account verification."
        ),
        "source_url": "https://navasakam.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "YSR Matsyakara Bharosa",
        "category": "Fisheries",
        "description": (
            "Annual fishing-ban relief of Rs. 10,000 to marine fishermen families "
            "and diesel subsidy support for registered fishing vessels."
        ),
        "eligibility_criteria": (
            "Active marine and inland fishermen aged 21 to 60 years holding "
            "valid Fisheries Department registration and biometric ID."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Fisherman Biometric ID / Boat Registration",
            "Bank Passbook",
            "Ration / Rice Card",
        ],
        "eligibility_rules": {
            "min_age": 21,
            "max_age": 60,
            "max_annual_income": 200000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Register vessel and crew records through the Village Fisheries "
            "Assistant at the local Grama Sachivalayam."
        ),
        "source_url": "https://fisheries.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Deepam 2.0 Free LPG Cylinder Scheme",
        "category": "Energy",
        "description": (
            "Subsidized domestic LPG refills (up to 3 free cylinders per year) "
            "credited via Direct Benefit Transfer for eligible households."
        ),
        "eligibility_criteria": (
            "BPL households holding an active domestic LPG connection and "
            "valid Andhra Pradesh Rice Card."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Active LPG Consumer Book / SV",
            "White Ration / Rice Card",
            "Aadhaar-linked Bank Account",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 200000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Link Aadhaar and Rice Card with your LPG distributor and complete "
            "e-KYC verification at the Sachivalayam or gas agency."
        ),
        "source_url": "https://civilsupplies.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "AP Skill Development & Youth Employment",
        "category": "Labour & Jobs",
        "description": (
            "Free industry-certified technical training, placement assistance, "
            "and stipend support for unemployed youth and job seekers."
        ),
        "eligibility_criteria": (
            "Unemployed youth aged 18 to 35 years residing in Andhra Pradesh "
            "with SSC, ITI, Diploma, or Degree qualification."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Educational Qualification Certificates",
            "Passport Photo",
            "Bank Account Details",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_age": 35,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Register online at the APSSDC portal, choose a district skill hub "
            "course, and attend batch counselling."
        ),
        "source_url": "https://www.apssdc.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "YSR Nethanna Nestham (Handloom Weavers)",
        "category": "Handlooms",
        "description": (
            "Annual financial aid of Rs. 24,000 per handloom weaver family owning "
            "a functional handloom to modernize looms and sustain livelihoods."
        ),
        "eligibility_criteria": (
            "BPL handloom weaver families in Andhra Pradesh owning at least one "
            "active traditional handloom verified by Textiles officials."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Handloom Ownership Verification",
            "White Ration / Rice Card",
            "Bank Passbook",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 150000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Apply at the Grama/Ward Sachivalayam for geo-tagged loom "
            "inspection by the Handlooms & Textiles department."
        ),
        "source_url": "https://handlooms.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Jagananna Thodu & PM SVANidhi Micro-Credit",
        "category": "Finance & MSME",
        "description": (
            "Interest-free working capital loans of Rs. 10,000 to Rs. 50,000 for "
            "street vendors, small traders, and traditional artisans."
        ),
        "eligibility_criteria": (
            "Street vendors, hawkers, and micro-artisans aged 18+ with valid "
            "vending or municipal trade identity."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Vendor Certificate / Recommendation Letter",
            "Bank Account Passbook",
            "Mobile Number linked to Aadhaar",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "max_annual_income": 250000,
            "allowed_states": ["Andhra Pradesh", "All India"],
        },
        "application_procedure": (
            "Submit vendor application via MEPMA/SERP at the Ward/Grama "
            "Sachivalayam or on the PM SVANidhi portal."
        ),
        "source_url": "https://pmsvanidhi.mohua.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "SADAREM Differently Abled Welfare & Aids",
        "category": "Differently Abled",
        "description": (
            "Disability assessment certification, assistive devices (motorized "
            "tricycles, hearing aids), education scholarships, and monthly pension."
        ),
        "eligibility_criteria": (
            "Residents with 40% or more permanent disability certified through "
            "the SADAREM medical board assessment."
        ),
        "required_documents": [
            "Aadhaar Card",
            "SADAREM Disability Certificate",
            "Income / Ration Card",
            "Passport Photograph",
        ],
        "eligibility_rules": {
            "max_annual_income": 200000,
            "allowed_states": ["Andhra Pradesh"],
        },
        "application_procedure": (
            "Book a SADAREM medical camp slot at MeeSeva or Sachivalayam and "
            "apply for pension or assistive devices."
        ),
        "source_url": "https://sadarem.ap.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "PM-KISAN Samman Nidhi (Central)",
        "category": "Agriculture",
        "description": (
            "Central sector income support of Rs. 6,000 per year in three equal "
            "installments directly into landholding farmer bank accounts."
        ),
        "eligibility_criteria": (
            "All landholding farmer families across India subject to institutional "
            "landholder and income-tax exclusion criteria."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Landholding Record / RoR",
            "Aadhaar-seeded Bank Account",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "allowed_states": ["Andhra Pradesh", "All India"],
        },
        "application_procedure": (
            "Register on pmkisan.gov.in or through the state agriculture officer / "
            "CSC center and complete e-KYC."
        ),
        "source_url": "https://pmkisan.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "Ayushman Bharat PM-JAY",
        "category": "Health",
        "description": (
            "National health assurance mission offering Rs. 5 lakh per family per "
            "year for cashless hospitalization across public and private hospitals."
        ),
        "eligibility_criteria": (
            "Economically vulnerable families listed in SECC database or covered "
            "under aligned state health assurance schemes, plus seniors aged 70+."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Ration Card / PMJAY Family ID",
        ],
        "eligibility_rules": {
            "max_annual_income": 300000,
            "allowed_states": ["Andhra Pradesh", "All India"],
        },
        "application_procedure": (
            "Check eligibility on beneficiary.nha.gov.in and generate your "
            "Ayushman card via e-KYC."
        ),
        "source_url": "https://pmjay.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
    {
        "name": "PM Vishwakarma Artisan & Craft Support",
        "category": "Finance & MSME",
        "description": (
            "Skill upgradation, Rs. 15,000 toolkit voucher, and collateral-free "
            "concessional credit up to Rs. 3 lakh for traditional artisans."
        ),
        "eligibility_criteria": (
            "Artisans and craftspeople aged 18+ engaged in 18 recognized "
            "traditional trades on an unorganized self-employed basis."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Mobile Number linked with Aadhaar",
            "Bank Account Details",
            "Ration Card",
        ],
        "eligibility_rules": {
            "min_age": 18,
            "allowed_states": ["Andhra Pradesh", "All India"],
        },
        "application_procedure": (
            "Apply at the nearest Common Service Centre (CSC) with Aadhaar "
            "biometric authentication for 3-tier verification."
        ),
        "source_url": "https://pmvishwakarma.gov.in",
        "last_verified_at": date(2026, 11, 1),
    },
)


def seed_default_schemes(
    db: Session,
    *,
    actor_user_id: int | None = None,
) -> list[GovernmentScheme]:
    existing_names = {
        name.strip().casefold()
        for name in db.scalars(select(GovernmentScheme.name))
    }
    created: list[GovernmentScheme] = []
    for item in DEFAULT_GOVERNMENT_SCHEMES:
        if item["name"].strip().casefold() in existing_names:
            continue
        scheme = GovernmentScheme(
            name=item["name"],
            category=item["category"],
            description=item["description"],
            eligibility_criteria=item["eligibility_criteria"],
            required_documents=list(item["required_documents"]),
            eligibility_rules=dict(item["eligibility_rules"]),
            application_procedure=item["application_procedure"],
            source_url=item["source_url"],
            last_verified_at=item["last_verified_at"],
            is_active=True,
        )
        db.add(scheme)
        db.flush()
        if actor_user_id is not None:
            snapshot = {
                **item,
                "last_verified_at": (
                    item["last_verified_at"].isoformat()
                    if item["last_verified_at"]
                    else None
                ),
            }
            db.add(
                SchemeUpdateHistory(
                    scheme_id=scheme.id,
                    changed_by_user_id=actor_user_id,
                    action="create",
                    snapshot=snapshot,
                )
            )
        created.append(scheme)
        existing_names.add(item["name"].strip().casefold())

    if created:
        db.commit()
        for scheme in created:
            db.refresh(scheme)
    return created


def count_active_schemes(db: Session) -> int:
    return (
        db.scalar(
            select(func.count(GovernmentScheme.id)).where(
                GovernmentScheme.is_active.is_(True)
            )
        )
        or 0
    )
