from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.utils import timezone


class Patient(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]
    GENDER_CHOICES = [
        ('Female', 'Female'),
        ('Male', 'Male'),
        ('Other', 'Other'),
    ]
    BLOOD_GROUP_CHOICES = [
        ('O+', 'O+'), ('O-', 'O-'),
        ('A+', 'A+'), ('A-', 'A-'),
        ('B+', 'B+'), ('B-', 'B-'),
        ('AB+', 'AB+'), ('AB-', 'AB-'),
    ]

    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='patient')
    patient_id = models.CharField(max_length=15, unique=True, blank=True, editable=False)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Active')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, null=True, blank=True, default='')
    id_number = models.CharField(
        max_length=8,
        unique=True,
        validators=[RegexValidator(regex=r'^[0-9]{7,8}$', message="National ID number must contain 7 or 8 digits.")]
    )
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20)
    date_of_birth = models.DateField()
    age = models.IntegerField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='Female')
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUP_CHOICES, default='O+')
    address = models.TextField()
    date_created = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.patient_id:
            last_patient = Patient.objects.order_by('-id').first()
            next_num = (last_patient.id + 1) if last_patient else 1
            while Patient.objects.filter(patient_id=f"PAT{next_num:06d}").exists():
                next_num += 1
            self.patient_id = f"PAT{next_num:06d}"
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name or ''}".strip()

    def __str__(self):
        return f"{self.patient_id} — {self.full_name}"


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('Senior Physician', 'Senior Physician'),
        ('Doctor', 'Doctor'),
        ('Nurse', 'Nurse'),
        ('Administrator', 'Administrator'),
        ('Patient', 'Patient'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userprofile')
    staff_code = models.CharField(max_length=30, blank=True, default='')
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default='Senior Physician')
    department = models.CharField(max_length=100, blank=True, default='Internal Medicine')
    specialization = models.CharField(max_length=100, blank=True, default='')
    phone_number = models.CharField(max_length=20, blank=True, default='+254 700 000 000')
    address = models.TextField(blank=True, default='')
    date_of_birth = models.DateField(null=True, blank=True)

    email_alerts = models.BooleanField(default=True)
    sms_reminders = models.BooleanField(default=True)
    compact_table = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.staff_code:
            prefix = "PAT" if self.role == "Patient" else "DOC"
            uid = self.user.id if self.user_id else 1
            self.staff_code = f"MED-{prefix}-{uid:03d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Appointment(models.Model):
    STATUS_CHOICES = [
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor_name = models.CharField(max_length=150)
    appointment_date = models.DateTimeField()
    reason = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Scheduled')

    def __str__(self):
        return f"{self.patient.full_name} · {self.doctor_name}"


class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medical_records')
    visit_date = models.DateField(default=timezone.localdate)
    diagnosis = models.CharField(max_length=255)
    doctor_name = models.CharField(max_length=150, default='')
    symptoms = models.TextField(blank=True, default='')
    lab_tests = models.TextField(blank=True, default='', help_text="e.g. CBC, Lipid Panel, HbA1c, MRI")
    treatment_notes = models.TextField(blank=True, default='')

    # Itemized Breakdown for Detailed Invoicing
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=1500.00)
    lab_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    procedure_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    medication_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=1500.00)

    treatment = models.TextField(blank=True, default='')
    date_created = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        # Calculate total amount automatically
        c_fee = float(self.consultation_fee or 0)
        l_fee = float(self.lab_fee or 0)
        p_fee = float(self.procedure_fee or 0)
        m_fee = float(self.medication_fee or 0)
        self.total_amount = c_fee + l_fee + p_fee + m_fee
        super().save(*args, **kwargs)

        # Auto-create or sync with Bill
        bill_desc = f"Medical Visit & Treatment ({self.diagnosis})"
        bill = Bill.objects.filter(patient=self.patient, description=bill_desc).first()
        if not bill:
            Bill.objects.create(
                patient=self.patient,
                description=bill_desc,
                amount=self.total_amount,
                due_date=self.visit_date,
                status='Pending'
            )
        else:
            bill.amount = self.total_amount
            bill.save()

    def __str__(self):
        return f"{self.patient.patient_id} - {self.diagnosis} (KES {self.total_amount})"


class Prescription(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Completed', 'Completed'),
    ]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='prescriptions')
    medication_name = models.CharField(max_length=200)
    dosage = models.CharField(max_length=100)
    frequency = models.CharField(max_length=100, default='Twice daily')
    duration = models.CharField(max_length=100, default='7 days')
    prescribed_by = models.CharField(max_length=150, default='')
    instructions = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    date_created = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.medication_name} for {self.patient.full_name}"


class Bill(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Paid', 'Paid'),
    ]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='bills')
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    due_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    date_created = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.patient.full_name} - KES {self.amount} ({self.status})"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', blank=True, null=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='notifications', blank=True, null=True)
    title = models.CharField(max_length=150, default='System Notification')
    message = models.TextField(default='')
    is_read = models.BooleanField(default=False)
    date_created = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title