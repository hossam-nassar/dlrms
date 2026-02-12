"""
Seed Data for DLRMS
Document Lifecycle & Renewal Management System

Creates:
- 4 Default Roles (Admin, Manager, Staff, Viewer)
- 1 Admin User (admin@fba.qa / admin123)
- 5 Document Types with field definitions and date event templates:
  1. Commercial Registration (CR)
  2. Trade License
  3. Lease Agreement
  4. Establishment Card (Employee)
  5. Vehicle Advertisement Permit

Run with: python -m app.scripts.seed_data
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.core.security import get_password_hash
from app.models.user import Role, User
from app.models.document_type import DocumentType, FieldDefinition, DateEventTemplate


def create_roles(db: Session) -> dict:
    """Create default roles."""
    roles_data = [
        {
            "name": "admin",
            "name_ar": "مدير النظام",
            "description": "Full system access with all permissions"
        },
        {
            "name": "manager",
            "name_ar": "مدير",
            "description": "Can manage documents, users and view reports"
        },
        {
            "name": "staff",
            "name_ar": "موظف",
            "description": "Can create and edit documents"
        },
        {
            "name": "viewer",
            "name_ar": "مشاهد",
            "description": "Read-only access to documents"
        }
    ]
    
    roles = {}
    for role_data in roles_data:
        existing = db.query(Role).filter(Role.name == role_data["name"]).first()
        if existing:
            roles[role_data["name"]] = existing
            print(f"  Role '{role_data['name']}' already exists")
        else:
            role = Role(**role_data)
            db.add(role)
            db.flush()
            roles[role_data["name"]] = role
            print(f"  Created role: {role_data['name']}")
    
    return roles


def create_admin_user(db: Session, admin_role: Role) -> User:
    """Create admin user."""
    existing = db.query(User).filter(User.email == "admin@fba.qa").first()
    if existing:
        print("  Admin user already exists")
        return existing
    
    admin = User(
        email="admin@fba.qa",
        username="admin",
        hashed_password=get_password_hash("admin123"),
        full_name="System Administrator",
        full_name_ar="مدير النظام",
        department="IT",
        department_ar="تكنولوجيا المعلومات",
        role_id=admin_role.id,
        is_active=True,
        is_superuser=True
    )
    db.add(admin)
    db.flush()
    print("  Created admin user: admin@fba.qa / admin123")
    return admin


def create_document_types(db: Session) -> list:
    """Create 5 document types with full field definitions."""
    document_types = []
    
    # =========================================================
    # 1. COMMERCIAL REGISTRATION (CR) - السجل التجاري
    # =========================================================
    cr_type = create_doc_type_if_not_exists(
        db,
        code="CR",
        name_en="Commercial Registration",
        name_ar="السجل التجاري",
        description="Company commercial registration certificate",
        description_ar="شهادة السجل التجاري للشركة",
        icon="building-2",
        color="#1E40AF"
    )
    if cr_type:
        document_types.append(cr_type)
        
        # CR Fields
        add_field(db, cr_type.id, "cr_number", "CR Number", "رقم السجل التجاري", "text", True, 1, is_unique=True)
        add_field(db, cr_type.id, "company_name_en", "Company Name (EN)", "اسم الشركة (إنجليزي)", "text", True, 2)
        add_field(db, cr_type.id, "company_name_ar", "Company Name (AR)", "اسم الشركة (عربي)", "text", True, 3)
        add_field(db, cr_type.id, "legal_form", "Legal Form", "الشكل القانوني", "dropdown", True, 4, 
                  dropdown_options=[
                      {"value": "llc", "label_en": "Limited Liability Company", "label_ar": "شركة ذات مسؤولية محدودة"},
                      {"value": "wll", "label_en": "With Limited Liability", "label_ar": "ذات مسؤولية محدودة"},
                      {"value": "qsc", "label_en": "Qatari Shareholding Company", "label_ar": "شركة مساهمة قطرية"},
                      {"value": "branch", "label_en": "Branch of Foreign Company", "label_ar": "فرع شركة أجنبية"},
                      {"value": "sole", "label_en": "Sole Proprietorship", "label_ar": "مؤسسة فردية"}
                  ])
        add_field(db, cr_type.id, "capital", "Capital (QAR)", "رأس المال (ريال)", "number", False, 5)
        add_field(db, cr_type.id, "activities", "Business Activities", "الأنشطة التجارية", "textarea", True, 6)
        add_field(db, cr_type.id, "registered_address", "Registered Address", "العنوان المسجل", "textarea", False, 7)
        
        # CR Date Events
        add_date_event(db, cr_type.id, "expiry_date", "Expiry Date", "تاريخ الانتهاء", True, True,
                       [90, 60, 30, 14, 7, 1])
        add_date_event(db, cr_type.id, "issue_date", "Issue Date", "تاريخ الإصدار", False, False)
    
    # =========================================================
    # 2. TRADE LICENSE - الرخصة التجارية
    # =========================================================
    tl_type = create_doc_type_if_not_exists(
        db,
        code="TL",
        name_en="Trade License",
        name_ar="الرخصة التجارية",
        description="Municipal trade license for business operations",
        description_ar="الرخصة التجارية البلدية لممارسة الأعمال",
        icon="file-badge",
        color="#059669"
    )
    if tl_type:
        document_types.append(tl_type)
        
        # TL Fields
        add_field(db, tl_type.id, "license_number", "License Number", "رقم الرخصة", "text", True, 1, is_unique=True)
        add_field(db, tl_type.id, "establishment_name", "Establishment Name", "اسم المنشأة", "text", True, 2)
        add_field(db, tl_type.id, "municipality", "Municipality", "البلدية", "dropdown", True, 3,
                  dropdown_options=[
                      {"value": "doha", "label_en": "Doha Municipality", "label_ar": "بلدية الدوحة"},
                      {"value": "rayyan", "label_en": "Al Rayyan Municipality", "label_ar": "بلدية الريان"},
                      {"value": "wakra", "label_en": "Al Wakra Municipality", "label_ar": "بلدية الوكرة"},
                      {"value": "khor", "label_en": "Al Khor Municipality", "label_ar": "بلدية الخور"},
                      {"value": "shamal", "label_en": "Al Shamal Municipality", "label_ar": "بلدية الشمال"},
                      {"value": "daayen", "label_en": "Al Daayen Municipality", "label_ar": "بلدية الضعاين"},
                      {"value": "shahaniya", "label_en": "Al Shahaniya Municipality", "label_ar": "بلدية الشحانية"},
                      {"value": "umslal", "label_en": "Umm Salal Municipality", "label_ar": "بلدية أم صلال"}
                  ])
        add_field(db, tl_type.id, "license_type", "License Type", "نوع الرخصة", "dropdown", True, 4,
                  dropdown_options=[
                      {"value": "commercial", "label_en": "Commercial", "label_ar": "تجاري"},
                      {"value": "industrial", "label_en": "Industrial", "label_ar": "صناعي"},
                      {"value": "professional", "label_en": "Professional", "label_ar": "مهني"},
                      {"value": "crafts", "label_en": "Crafts", "label_ar": "حرفي"}
                  ])
        add_field(db, tl_type.id, "location_zone", "Zone/Area", "المنطقة", "text", False, 5)
        add_field(db, tl_type.id, "building_number", "Building Number", "رقم المبنى", "text", False, 6)
        add_field(db, tl_type.id, "street", "Street", "الشارع", "text", False, 7)
        
        # TL Date Events
        add_date_event(db, tl_type.id, "expiry_date", "Expiry Date", "تاريخ الانتهاء", True, True,
                       [60, 30, 14, 7, 1])
        add_date_event(db, tl_type.id, "issue_date", "Issue Date", "تاريخ الإصدار", False, False)
    
    # =========================================================
    # 3. LEASE AGREEMENT - عقد الإيجار
    # =========================================================
    lease_type = create_doc_type_if_not_exists(
        db,
        code="LEASE",
        name_en="Lease Agreement",
        name_ar="عقد الإيجار",
        description="Property or office lease contract",
        description_ar="عقد إيجار العقار أو المكتب",
        icon="home",
        color="#7C3AED"
    )
    if lease_type:
        document_types.append(lease_type)
        
        # Lease Fields
        add_field(db, lease_type.id, "contract_number", "Contract Number", "رقم العقد", "text", True, 1, is_unique=True)
        add_field(db, lease_type.id, "property_type", "Property Type", "نوع العقار", "dropdown", True, 2,
                  dropdown_options=[
                      {"value": "office", "label_en": "Office Space", "label_ar": "مكتب"},
                      {"value": "warehouse", "label_en": "Warehouse", "label_ar": "مستودع"},
                      {"value": "retail", "label_en": "Retail Shop", "label_ar": "محل تجاري"},
                      {"value": "land", "label_en": "Land", "label_ar": "أرض"},
                      {"value": "villa", "label_en": "Villa", "label_ar": "فيلا"},
                      {"value": "apartment", "label_en": "Apartment", "label_ar": "شقة"},
                      {"value": "industrial", "label_en": "Industrial Unit", "label_ar": "وحدة صناعية"}
                  ])
        add_field(db, lease_type.id, "landlord_name", "Landlord Name", "اسم المالك", "text", True, 3)
        add_field(db, lease_type.id, "property_address", "Property Address", "عنوان العقار", "textarea", True, 4)
        add_field(db, lease_type.id, "area_sqm", "Area (sqm)", "المساحة (م²)", "number", False, 5)
        add_field(db, lease_type.id, "annual_rent", "Annual Rent (QAR)", "الإيجار السنوي (ريال)", "number", True, 6)
        add_field(db, lease_type.id, "payment_frequency", "Payment Frequency", "دورية الدفع", "dropdown", False, 7,
                  dropdown_options=[
                      {"value": "monthly", "label_en": "Monthly", "label_ar": "شهري"},
                      {"value": "quarterly", "label_en": "Quarterly", "label_ar": "ربع سنوي"},
                      {"value": "semi_annual", "label_en": "Semi-Annual", "label_ar": "نصف سنوي"},
                      {"value": "annual", "label_en": "Annual", "label_ar": "سنوي"}
                  ])
        add_field(db, lease_type.id, "security_deposit", "Security Deposit (QAR)", "مبلغ التأمين (ريال)", "number", False, 8)
        
        # Lease Date Events
        add_date_event(db, lease_type.id, "end_date", "Lease End Date", "تاريخ انتهاء العقد", True, True,
                       [90, 60, 30, 14])
        add_date_event(db, lease_type.id, "start_date", "Lease Start Date", "تاريخ بداية العقد", True, False)
        add_date_event(db, lease_type.id, "renewal_notice", "Renewal Notice Deadline", "موعد إشعار التجديد", False, False,
                       [30, 14, 7])
    
    # =========================================================
    # 4. ESTABLISHMENT CARD (QID/RP) - بطاقة المنشأة / الإقامة
    # =========================================================
    estab_type = create_doc_type_if_not_exists(
        db,
        code="ESTAB",
        name_en="Establishment Card",
        name_ar="بطاقة المنشأة",
        description="Employee establishment ID card or residence permit",
        description_ar="بطاقة هوية الموظف أو تصريح الإقامة",
        icon="id-card",
        color="#DC2626"
    )
    if estab_type:
        document_types.append(estab_type)
        
        # Establishment Card Fields
        add_field(db, estab_type.id, "qid_number", "QID Number", "رقم البطاقة الشخصية", "text", True, 1, is_unique=True,
                  validation_rules={"pattern": "^[0-9]{11}$", "message": "QID must be 11 digits"})
        add_field(db, estab_type.id, "employee_name_en", "Employee Name (EN)", "اسم الموظف (إنجليزي)", "text", True, 2)
        add_field(db, estab_type.id, "employee_name_ar", "Employee Name (AR)", "اسم الموظف (عربي)", "text", False, 3)
        add_field(db, estab_type.id, "nationality", "Nationality", "الجنسية", "text", True, 4)
        add_field(db, estab_type.id, "job_title", "Job Title", "المسمى الوظيفي", "text", True, 5)
        add_field(db, estab_type.id, "job_title_ar", "Job Title (AR)", "المسمى الوظيفي (عربي)", "text", False, 6)
        add_field(db, estab_type.id, "sponsor", "Sponsor/Company", "الكفيل/الشركة", "text", True, 7)
        add_field(db, estab_type.id, "employee_id", "Employee ID", "الرقم الوظيفي", "text", False, 8)
        add_field(db, estab_type.id, "passport_number", "Passport Number", "رقم جواز السفر", "text", False, 9)
        add_field(db, estab_type.id, "blood_type", "Blood Type", "فصيلة الدم", "dropdown", False, 10,
                  dropdown_options=[
                      {"value": "a_pos", "label_en": "A+", "label_ar": "A+"},
                      {"value": "a_neg", "label_en": "A-", "label_ar": "A-"},
                      {"value": "b_pos", "label_en": "B+", "label_ar": "B+"},
                      {"value": "b_neg", "label_en": "B-", "label_ar": "B-"},
                      {"value": "ab_pos", "label_en": "AB+", "label_ar": "AB+"},
                      {"value": "ab_neg", "label_en": "AB-", "label_ar": "AB-"},
                      {"value": "o_pos", "label_en": "O+", "label_ar": "O+"},
                      {"value": "o_neg", "label_en": "O-", "label_ar": "O-"}
                  ])
        
        # Establishment Card Date Events
        add_date_event(db, estab_type.id, "expiry_date", "QID Expiry Date", "تاريخ انتهاء البطاقة", True, True,
                       [90, 60, 30, 14, 7])
        add_date_event(db, estab_type.id, "passport_expiry", "Passport Expiry", "تاريخ انتهاء الجواز", False, False,
                       [180, 90, 60, 30])
        add_date_event(db, estab_type.id, "medical_expiry", "Medical Fitness Expiry", "تاريخ انتهاء الفحص الطبي", False, False,
                       [60, 30, 14])
    
    # =========================================================
    # 5. VEHICLE ADVERTISEMENT PERMIT - تصريح إعلان المركبة
    # =========================================================
    vap_type = create_doc_type_if_not_exists(
        db,
        code="VAP",
        name_en="Vehicle Advertisement Permit",
        name_ar="تصريح إعلان المركبة",
        description="Permit for vehicle advertising/branding",
        description_ar="تصريح للإعلان على المركبات",
        icon="car",
        color="#EA580C"
    )
    if vap_type:
        document_types.append(vap_type)
        
        # VAP Fields
        add_field(db, vap_type.id, "permit_number", "Permit Number", "رقم التصريح", "text", True, 1, is_unique=True)
        add_field(db, vap_type.id, "plate_number", "Plate Number", "رقم اللوحة", "text", True, 2)
        add_field(db, vap_type.id, "vehicle_type", "Vehicle Type", "نوع المركبة", "dropdown", True, 3,
                  dropdown_options=[
                      {"value": "car", "label_en": "Car", "label_ar": "سيارة"},
                      {"value": "suv", "label_en": "SUV", "label_ar": "دفع رباعي"},
                      {"value": "van", "label_en": "Van", "label_ar": "فان"},
                      {"value": "truck", "label_en": "Truck", "label_ar": "شاحنة"},
                      {"value": "bus", "label_en": "Bus", "label_ar": "حافلة"},
                      {"value": "motorcycle", "label_en": "Motorcycle", "label_ar": "دراجة نارية"}
                  ])
        add_field(db, vap_type.id, "vehicle_make", "Make/Brand", "الشركة المصنعة", "text", True, 4)
        add_field(db, vap_type.id, "vehicle_model", "Model", "الموديل", "text", True, 5)
        add_field(db, vap_type.id, "vehicle_year", "Year", "سنة الصنع", "number", False, 6)
        add_field(db, vap_type.id, "vehicle_color", "Color", "اللون", "text", False, 7)
        add_field(db, vap_type.id, "ad_type", "Advertisement Type", "نوع الإعلان", "dropdown", True, 8,
                  dropdown_options=[
                      {"value": "full_wrap", "label_en": "Full Vehicle Wrap", "label_ar": "تغليف كامل"},
                      {"value": "partial_wrap", "label_en": "Partial Wrap", "label_ar": "تغليف جزئي"},
                      {"value": "magnetic", "label_en": "Magnetic Signs", "label_ar": "لافتات مغناطيسية"},
                      {"value": "sticker", "label_en": "Stickers/Decals", "label_ar": "ملصقات"}
                  ])
        add_field(db, vap_type.id, "ad_content", "Advertisement Content", "محتوى الإعلان", "textarea", False, 9)
        add_field(db, vap_type.id, "issuing_dept", "Issuing Department", "الجهة المصدرة", "text", False, 10)
        
        # VAP Date Events
        add_date_event(db, vap_type.id, "expiry_date", "Permit Expiry", "تاريخ انتهاء التصريح", True, True,
                       [60, 30, 14, 7])
        add_date_event(db, vap_type.id, "issue_date", "Issue Date", "تاريخ الإصدار", False, False)
        add_date_event(db, vap_type.id, "vehicle_reg_expiry", "Vehicle Registration Expiry", "تاريخ انتهاء رخصة السيارة", False, False,
                       [30, 14, 7])
    
    return document_types


def create_doc_type_if_not_exists(db: Session, code: str, name_en: str, name_ar: str, 
                                   description: str, description_ar: str, icon: str, color: str) -> DocumentType:
    """Create document type if it doesn't exist."""
    existing = db.query(DocumentType).filter(DocumentType.code == code).first()
    if existing:
        print(f"  Document type '{code}' already exists")
        return None
    
    doc_type = DocumentType(
        code=code,
        name_en=name_en,
        name_ar=name_ar,
        description=description,
        description_ar=description_ar,
        icon=icon,
        color=color,
        is_active=True
    )
    db.add(doc_type)
    db.flush()
    print(f"  Created document type: {code} - {name_en}")
    return doc_type


def add_field(db: Session, doc_type_id: int, field_key: str, label_en: str, label_ar: str,
              field_type: str, is_required: bool, display_order: int, 
              is_unique: bool = False, dropdown_options: list = None, 
              validation_rules: dict = None) -> FieldDefinition:
    """Add field definition to document type."""
    field = FieldDefinition(
        document_type_id=doc_type_id,
        field_key=field_key,
        label_en=label_en,
        label_ar=label_ar,
        field_type=field_type,
        is_required=is_required,
        is_unique=is_unique,
        display_order=display_order,
        dropdown_options=dropdown_options,
        validation_rules=validation_rules,
        is_searchable=True
    )
    db.add(field)
    return field


def add_date_event(db: Session, doc_type_id: int, event_key: str, label_en: str, label_ar: str,
                   is_required: bool, is_primary_expiry: bool, notify_days: list = None) -> DateEventTemplate:
    """Add date event template to document type."""
    notify_rules = None
    if notify_days:
        notify_rules = [{"days_before": d, "channel": "both"} for d in notify_days]
    
    event = DateEventTemplate(
        document_type_id=doc_type_id,
        event_key=event_key,
        label_en=label_en,
        label_ar=label_ar,
        is_required=is_required,
        is_primary_expiry=is_primary_expiry,
        default_notify_rules=notify_rules
    )
    db.add(event)
    return event


def run_seed():
    """Run all seed operations."""
    print("\n" + "="*60)
    print("DLRMS - Database Seed Script")
    print("="*60)
    
    db = SessionLocal()
    try:
        print("\n[1/3] Creating roles...")
        roles = create_roles(db)
        
        print("\n[2/3] Creating admin user...")
        create_admin_user(db, roles["admin"])
        
        print("\n[3/3] Creating document types...")
        create_document_types(db)
        
        db.commit()
        print("\n" + "="*60)
        print("✓ Seed completed successfully!")
        print("="*60)
        print("\nAdmin Login:")
        print("  Email: admin@fba.qa")
        print("  Password: admin123")
        print("="*60 + "\n")
        
    except Exception as e:
        db.rollback()
        print(f"\n✗ Error during seeding: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
