from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Department,
    DepartmentUpdateHistory,
    GovernmentService,
    GovernmentServiceUpdateHistory,
)

DEFAULT_DEPARTMENTS: tuple[dict[str, str], ...] = (
    {
        "department_name": "Revenue & MeeSeva Department",
        "description": (
            "Issues caste, income, residence, and land record certificates through "
            "MeeSeva and Grama/Ward Sachivalayam counters."
        ),
    },
    {
        "department_name": "Municipal Administration",
        "description": (
            "Manages birth and death registrations, property tax, municipal trade "
            "licenses, and urban civic administration."
        ),
    },
    {
        "department_name": "Water Resources Department",
        "description": (
            "Handles household municipal water tap connections, drinking water "
            "pipelines, and water supply maintenance."
        ),
    },
    {
        "department_name": "Electricity Department",
        "description": (
            "Handles new domestic power connections, meter updates, load changes, "
            "and power supply restoration."
        ),
    },
    {
        "department_name": "Public Works Department",
        "description": (
            "Maintains public roads, drains, street lighting infrastructure, and "
            "civic engineering works."
        ),
    },
    {
        "department_name": "Public Health Department",
        "description": (
            "Coordinates public health clinics, sanitation inspections, and citizen "
            "health card support."
        ),
    },
    {
        "department_name": "Agriculture Department",
        "description": (
            "Supports Rythu Bharosa Kendras (RBK), e-Crop verification, and farmer "
            "land and input services."
        ),
    },
    {
        "department_name": "Education Department",
        "description": (
            "Administers school and college scholarship verifications, bonafide "
            "records, and student services."
        ),
    },
    {
        "department_name": "Pensions and Welfare Department",
        "description": (
            "Manages social security pensions, senior citizen and disability IDs, "
            "and welfare beneficiary verifications."
        ),
    },
    {
        "department_name": "Public Safety Department",
        "description": (
            "Handles neighborhood safety coordination, civic hazard alerts, and "
            "public emergency support."
        ),
    },
    {
        "department_name": "Civil Supplies Department",
        "description": (
            "Manages Rice Cards, family member additions or splits, fair price "
            "shops, and LPG subsidy linkages."
        ),
    },
    {
        "department_name": "General Public Services Department",
        "description": (
            "Provides general Grama/Ward Sachivalayam citizen facilitation and "
            "multi-department grievance routing."
        ),
    },
)

DEFAULT_GOVERNMENT_SERVICES: tuple[dict, ...] = (
    {
        "department_name": "Revenue & MeeSeva Department",
        "name": "Income Certificate (MeeSeva)",
        "category": "Revenue Certificates",
        "description": (
            "Official annual household income certificate issued by the Tahsildar "
            "for scholarships, fee reimbursement, and welfare eligibility."
        ),
        "eligibility_information": (
            "Residents of Andhra Pradesh applying for academic, medical, or "
            "state welfare income verification."
        ),
        "required_documents": [
            "Aadhaar Card",
            "White Ration / Rice Card",
            "Salary Slip or Self-Declaration of Income",
            "Passport Photograph",
        ],
        "application_procedure": (
            "Submit the MeeSeva application at a Grama/Ward Sachivalayam or "
            "MeeSeva center for VRO/RI field verification and Tahsildar e-sign."
        ),
        "source_url": "https://ap.meeseva.gov.in",
    },
    {
        "department_name": "Revenue & MeeSeva Department",
        "name": "Integrated Community / Caste Certificate",
        "category": "Revenue Certificates",
        "description": (
            "Integrated certificate verifying caste, nativity, and date of birth "
            "for educational admissions, employment, and welfare schemes."
        ),
        "eligibility_information": (
            "Permanent residents belonging to recognized SC, ST, BC, or EWS "
            "communities with valid family/school records."
        ),
        "required_documents": [
            "Aadhaar Card",
            "School Study / Transfer Certificate",
            "Parent Caste Certificate (if available)",
            "Ration / Rice Card",
        ],
        "application_procedure": (
            "Apply through MeeSeva or Grama/Ward Sachivalayam Digital Assistant "
            "with supporting family records for Revenue Inspector verification."
        ),
        "source_url": "https://ap.meeseva.gov.in",
    },
    {
        "department_name": "Revenue & MeeSeva Department",
        "name": "Residence / Nativity Certificate",
        "category": "Revenue Certificates",
        "description": (
            "Official proof of local residence duration required for state-level "
            "admissions, recruitment, and civic allotments."
        ),
        "eligibility_information": (
            "Citizens residing continuously in the mandal or ward for the "
            "prescribed local residency period."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Ration Card / Voter ID",
            "Utility Bill or House Tax Receipt",
            "Study Certificates (for students)",
        ],
        "application_procedure": (
            "File the request at MeeSeva or Sachivalayam along with address "
            "proofs; Tahsildar issues the digitally signed certificate after inquiry."
        ),
        "source_url": "https://ap.meeseva.gov.in",
    },
    {
        "department_name": "Revenue & MeeSeva Department",
        "name": "Adangal / Pahani & 1B Land Record Extract",
        "category": "Land Records",
        "description": (
            "Certified Webland extract showing survey number, extent, crop "
            "particulars, and pattadar ownership details."
        ),
        "eligibility_information": (
            "Agricultural landowners, tenant cultivators, and applicants needing "
            "certified land title extracts."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Survey Number & Village Details",
            "Pattadar Passbook (if available)",
        ],
        "application_procedure": (
            "Request a certified Webland 1B or Adangal copy at MeeSeva or "
            "download informational copies via the official Webland portal."
        ),
        "source_url": "https://webland.ap.gov.in",
    },
    {
        "department_name": "Municipal Administration",
        "name": "Birth & Death Certificate Registration",
        "category": "Civil Registration",
        "description": (
            "Registration and certified issuance of municipal or panchayat birth "
            "and death records via CRVS/UBD portals."
        ),
        "eligibility_information": (
            "Parents, next of kin, or authorized hospital/family representatives "
            "for events occurring within municipal or gram panchayat limits."
        ),
        "required_documents": [
            "Hospital Birth / Death Discharge Summary",
            "Parents or Informant Aadhaar Cards",
            "Address Proof",
        ],
        "application_procedure": (
            "Apply at the Ward/Grama Sachivalayam or CDMA portal within 21 days "
            "(or with SDM order for delayed registration)."
        ),
        "source_url": "https://ubd.ap.gov.in",
    },
    {
        "department_name": "Municipal Administration",
        "name": "Property Tax Assessment & Mutation",
        "category": "Municipal Services",
        "description": (
            "New house tax assessment, title transfer mutation after property "
            "registration, and online tax receipt issuance."
        ),
        "eligibility_information": (
            "Urban property owners with registered sale deeds or approved "
            "building plan permissions in ULB limits."
        ),
        "required_documents": [
            "Registered Sale Deed / Title Document",
            "Encumbrance Certificate (EC)",
            "Approved Building Plan",
            "Aadhaar Card",
        ],
        "application_procedure": (
            "Apply online on the CDMA portal or at the Ward Sachivalayam "
            "Citizen Service Center for municipal revenue inspection."
        ),
        "source_url": "https://cdma.ap.gov.in",
    },
    {
        "department_name": "Municipal Administration",
        "name": "Municipal Trade License Application & Renewal",
        "category": "Municipal Services",
        "description": (
            "Issuance and annual renewal of municipal trade licenses for shops, "
            "eateries, workshops, and commercial establishments."
        ),
        "eligibility_information": (
            "Commercial establishments operating within municipal corporation "
            "or municipality boundaries."
        ),
        "required_documents": [
            "Aadhaar Card & PAN Card",
            "Shop Lease Deed or Property Tax Receipt",
            "Premises Sketch / Photos",
        ],
        "application_procedure": (
            "Submit trade details through the CDMA/MeeSeva portal and pay the "
            "prescribed municipal license fee after sanitary inspection."
        ),
        "source_url": "https://cdma.ap.gov.in",
    },
    {
        "department_name": "Water Resources Department",
        "name": "Household Municipal Water Tap Connection",
        "category": "Water & Utilities",
        "description": (
            "New domestic drinking water tap connection, meter installation, and "
            "tap reconnection service for residential premises."
        ),
        "eligibility_information": (
            "Residential property owners or authorized occupants with valid "
            "property assessment in the service area."
        ),
        "required_documents": [
            "Property Tax Receipt / Assessment Number",
            "Aadhaar Card",
            "Site Ownership or Occupancy Proof",
        ],
        "application_procedure": (
            "Apply at the Ward/Grama Sachivalayam or CDMA water tap portal; "
            "engineering staff inspect feasibility before sanction."
        ),
        "source_url": "https://cdma.ap.gov.in",
    },
    {
        "department_name": "Electricity Department",
        "name": "New Domestic Electricity Service Connection",
        "category": "Electricity",
        "description": (
            "Application for new domestic power connection, contracted load "
            "enhancement, or meter category change."
        ),
        "eligibility_information": (
            "Homeowners or tenants with valid premises proof requiring LT "
            "domestic electricity supply."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Property Ownership / Rental Agreement",
            "Wiring Completion Certificate (if applicable)",
        ],
        "application_procedure": (
            "Submit the new service request on the DISCOM portal (APSPDCL / "
            "APEPDCL) or at a MeeSeva/Sachivalayam counter."
        ),
        "source_url": "https://www.apspdcl.in",
    },
    {
        "department_name": "Civil Supplies Department",
        "name": "New Rice Card / Member Addition & Split",
        "category": "Civil Supplies",
        "description": (
            "Issuance of a new household Rice Card, addition of family members, "
            "family card splitting, and address update."
        ),
        "eligibility_information": (
            "Eligible resident households meeting state Civil Supplies income "
            "and asset norms with e-KYC completed."
        ),
        "required_documents": [
            "Aadhaar Cards of All Family Members",
            "Marriage / Birth Certificate (for additions)",
            "Existing Rice Card Number (for split/update)",
        ],
        "application_procedure": (
            "Apply through the Grama/Ward Sachivalayam Digital Assistant with "
            "biometric e-KYC and Civil Supplies field verification."
        ),
        "source_url": "https://epdsap.ap.gov.in",
    },
    {
        "department_name": "Pensions and Welfare Department",
        "name": "Senior Citizen & Disability Welfare ID Card",
        "category": "Social Welfare",
        "description": (
            "Facilitation of SADAREM disability assessment slots and Senior "
            "Citizen welfare identity verification."
        ),
        "eligibility_information": (
            "Residents aged 60+ or persons with 40%+ certified disability "
            "seeking state welfare concessions and pension linkage."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Age Proof / Medical Records",
            "Passport Photograph",
            "Ration / Rice Card",
        ],
        "application_procedure": (
            "Book a SADAREM medical board slot or submit senior citizen ID "
            "verification at MeeSeva or the Sachivalayam welfare desk."
        ),
        "source_url": "https://sspensions.ap.gov.in",
    },
    {
        "department_name": "Agriculture Department",
        "name": "Farmer e-Crop & Land Seed Verification (RBK)",
        "category": "Agriculture",
        "description": (
            "Seasonal e-Crop booking, biometric e-KYC, and seed/input subsidy "
            "registration at Village Rythu Bharosa Kendras."
        ),
        "eligibility_information": (
            "Cultivating farmers and CCRC tenant farmers cultivating notified "
            "kharif or rabi crops."
        ),
        "required_documents": [
            "Aadhaar Card",
            "Pattadar Passbook or CCRC Card",
            "Bank Account Passbook",
        ],
        "application_procedure": (
            "Visit the village Rythu Bharosa Kendra (RBK) with the Village "
            "Agriculture Assistant for geo-tagged crop booking and e-KYC."
        ),
        "source_url": "https://karshak.ap.gov.in",
    },
)


def seed_default_services(
    db: Session,
    *,
    actor_user_id: int | None = None,
) -> tuple[list[Department], list[GovernmentService]]:
    """Idempotently seed default CivicAI departments and MeeSeva services."""
    existing_departments = {
        dept.department_name.strip().casefold(): dept
        for dept in db.scalars(select(Department))
    }
    created_departments: list[Department] = []
    for item in DEFAULT_DEPARTMENTS:
        key = item["department_name"].strip().casefold()
        if key in existing_departments:
            continue
        department = Department(
            department_name=item["department_name"],
            description=item["description"],
            is_active=True,
        )
        db.add(department)
        db.flush()
        if actor_user_id is not None:
            db.add(
                DepartmentUpdateHistory(
                    department_id=department.id,
                    changed_by_user_id=actor_user_id,
                    action="create",
                    snapshot={
                        "department_name": department.department_name,
                        "description": department.description,
                        "is_active": True,
                    },
                )
            )
        existing_departments[key] = department
        created_departments.append(department)

    existing_service_names = {
        name.strip().casefold()
        for name in db.scalars(select(GovernmentService.name))
    }
    created_services: list[GovernmentService] = []
    for item in DEFAULT_GOVERNMENT_SERVICES:
        service_key = item["name"].strip().casefold()
        if service_key in existing_service_names:
            continue
        department = existing_departments[item["department_name"].strip().casefold()]
        service = GovernmentService(
            department_id=department.id,
            name=item["name"],
            category=item["category"],
            description=item["description"],
            eligibility_information=item["eligibility_information"],
            required_documents=list(item["required_documents"]),
            application_procedure=item["application_procedure"],
            source_url=item["source_url"],
            is_active=True,
        )
        db.add(service)
        db.flush()
        if actor_user_id is not None:
            db.add(
                GovernmentServiceUpdateHistory(
                    service_id=service.id,
                    changed_by_user_id=actor_user_id,
                    action="create",
                    snapshot={
                        "department_id": department.id,
                        "name": service.name,
                        "category": service.category,
                        "description": service.description,
                        "eligibility_information": service.eligibility_information,
                        "required_documents": list(service.required_documents),
                        "application_procedure": service.application_procedure,
                        "source_url": service.source_url,
                        "is_active": True,
                    },
                )
            )
        existing_service_names.add(service_key)
        created_services.append(service)

    if created_departments or created_services:
        db.commit()
        for department in created_departments:
            db.refresh(department)
        for service in created_services:
            db.refresh(service)

    return created_departments, created_services
