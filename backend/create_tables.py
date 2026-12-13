from app.core.database import Base, engine
from app.models import (
    Complaint,
    ComplaintHistory,
    Department,
    DepartmentUpdateHistory,
    GovernmentScheme,
    GovernmentService,
    GovernmentServiceUpdateHistory,
    Notification,
    ComplaintAction,
    SchemeUpdateHistory,
    SchemeApplication,
    SchemeApplicationHistory,
    SchemeApplicationDocument,
    SchemeApplicationDocumentHistory,
    ServiceRequest,
    ServiceRequestHistory,
    ServiceRequestDocument,
    User,
)

if engine is None:
    raise RuntimeError("Set DATABASE_URL in backend/.env before creating tables.")

Base.metadata.create_all(bind=engine)
print("CivicAI database tables created successfully!")
