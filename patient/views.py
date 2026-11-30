from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login as auth_login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .models import (
    Patient, Appointment, MedicalRecord, Prescription,
    Bill, Notification, UserProfile
)
from .forms import (
    PatientForm, AppointmentForm, MedicalRecordForm,
    PrescriptionForm, BillForm, CustomUserRegistrationForm,
    UserLoginForm
)


def _get_or_create_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def _flash_form_errors(request, form, prefix=""):
    for field, errors in form.errors.items():
        field_label = form.fields[field].label if field in form.fields and form.fields[field].label else field.replace('_', ' ').title()
        for error in errors:
            messages.error(request, f"{prefix}{field_label}: {error}")


@never_cache
def index(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CustomUserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            _get_or_create_profile(user)
            auth_login(request, user)
            messages.success(request, f"Welcome to MediCare, {user.get_full_name() or user.username}!")
            return redirect('dashboard')
        else:
            _flash_form_errors(request, form)
    else:
        form = CustomUserRegistrationForm()

    return render(request, 'index.html', {'form': form})


@never_cache
def login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            _get_or_create_profile(user)
            auth_login(request, user)
            messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password. Please try again.")
    else:
        form = UserLoginForm()

    return render(request, 'login.html', {'form': form})


@never_cache
def user_logout(request):
    logout(request)
    request.session.flush()
    messages.success(request, "You have been completely logged out.")
    response = redirect('login')
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


@never_cache
@login_required(login_url='login')
def dashboard(request):
    user_profile = _get_or_create_profile(request.user)
    today_str = timezone.localdate().isoformat()

    query = request.GET.get('q', '').strip()
    patients = Patient.objects.all().order_by('-id')
    if query:
        patients = patients.filter(
            Q(patient_id__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(id_number__icontains=query) |
            Q(email__icontains=query) |
            Q(phone_number__icontains=query) |
            Q(blood_group__icontains=query)
        )

    last_patient = Patient.objects.order_by('-id').first()
    next_num = (last_patient.id + 1) if last_patient else 1
    while Patient.objects.filter(patient_id=f"PAT{next_num:06d}").exists():
        next_num += 1
    next_patient_id = f"PAT{next_num:06d}"

    appointments_list = Appointment.objects.select_related('patient').order_by('-appointment_date')
    medical_records_list = MedicalRecord.objects.select_related('patient').order_by('-visit_date', '-id')
    prescriptions_list = Prescription.objects.select_related('patient').order_by('-date_created')
    bills_list = Bill.objects.select_related('patient').order_by('-date_created')

    upcoming_appointments = appointments_list.filter(status='Scheduled')[:6]
    outstanding_bills = bills_list.filter(status='Pending')[:6]
    unread_notification_count = appointments_list.filter(status='Scheduled').count() + bills_list.filter(status='Pending').count()

    full_name = request.user.get_full_name().strip() or request.user.username
    name_parts = [p for p in full_name.replace('Dr.', '').strip().split() if p]
    if len(name_parts) >= 2:
        user_initials = (name_parts[0][0] + name_parts[-1][0]).upper()
    else:
        user_initials = full_name[:2].upper()

    default_doctor = full_name if 'Dr' in full_name else f"Dr. {full_name}"

    context = {
        'today': today_str,
        'user_profile': user_profile,
        'user_initials': user_initials,
        'patients': patients,
        'next_patient_id': next_patient_id,
        'form': PatientForm(initial={'patient_id': next_patient_id, 'status': 'Active'}),
        'appointment_form': AppointmentForm(initial={'doctor_name': default_doctor}),
        'medical_record_form': MedicalRecordForm(initial={'visit_date': today_str, 'doctor_name': default_doctor, 'consultation_fee': 1500.00, 'lab_fee': 0.00, 'procedure_fee': 0.00, 'medication_fee': 0.00}),
        'prescription_form': PrescriptionForm(initial={'prescribed_by': default_doctor}),
        'bill_form': BillForm(initial={'due_date': today_str}),
        'appointments': appointments_list,
        'medical_records': medical_records_list,
        'prescriptions': prescriptions_list,
        'bills': bills_list,
        'upcoming_appointments': upcoming_appointments,
        'outstanding_bills': outstanding_bills,
        'unread_notification_count': unread_notification_count,
        'patient_count': Patient.objects.count(),
        'appointment_count': appointments_list.count(),
        'medical_record_count': medical_records_list.count(),
        'prescription_count': prescriptions_list.count(),
        'pending_bill_count': bills_list.filter(status='Pending').count(),
    }
    return render(request, 'dashboard.html', context)


@login_required(login_url='login')
@require_POST
def add_patient(request):
    form = PatientForm(request.POST)
    if form.is_valid():
        patient = form.save()
        messages.success(request, f"Patient {patient.patient_id} ({patient.full_name}) registered successfully!")
    else:
        _flash_form_errors(request, form, prefix="Add Patient — ")
    return redirect('dashboard')


@login_required(login_url='login')
@require_POST
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST, instance=patient)
    if form.is_valid():
        form.save()
        messages.success(request, f"Patient {patient.patient_id} updated successfully!")
    else:
        _flash_form_errors(request, form, prefix="Edit Patient — ")
    return redirect('dashboard')


@login_required(login_url='login')
@require_POST
def patient_delete(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    pid = patient.patient_id
    name = patient.full_name
    patient.delete()
    messages.success(request, f"Patient {pid} — {name} deleted successfully.")
    return redirect('dashboard')


@login_required(login_url='login')
@require_POST
def profile(request):
    user = request.user
    user_profile = _get_or_create_profile(user)

    full_name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip()
    staff_code = request.POST.get('staff_code', '').strip()
    phone_number = request.POST.get('phone_number', '').strip()
    role = request.POST.get('role', 'Senior Physician').strip()
    department = request.POST.get('department', '').strip()

    if full_name:
        parts = full_name.split(None, 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ''

    if email:
        user.email = email
    user.save()

    if staff_code:
        user_profile.staff_code = staff_code
    user_profile.phone_number = phone_number
    user_profile.role = role
    user_profile.department = department
    user_profile.save()

    messages.success(request, "Personal information and department credentials updated!")
    return redirect(f"{reverse('dashboard')}#section-profile")


@login_required(login_url='login')
@require_POST
def bookappointment(request):
    form = AppointmentForm(request.POST)
    if form.is_valid():
        appt = form.save()
        messages.success(request, f"Appointment scheduled for {appt.patient.full_name} with {appt.doctor_name}!")
    else:
        _flash_form_errors(request, form, prefix="Appointment — ")
    return redirect(f"{reverse('dashboard')}#section-appointments")


@login_required(login_url='login')
@require_POST
def update_appointment_status(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    new_status = request.POST.get('status')
    if new_status in ['Scheduled', 'Completed', 'Cancelled']:
        appt.status = new_status
        appt.save()
        messages.success(request, f"Appointment for {appt.patient.full_name} marked as {new_status}.")
    return redirect(f"{reverse('dashboard')}#section-appointments")


# Add Medical Record
@login_required(login_url='login')
@require_POST
def add_medical_record(request):
    form = MedicalRecordForm(request.POST)
    if form.is_valid():
        rec = form.save(commit=False)
        rec.treatment = rec.treatment_notes
        rec.save()
        messages.success(request, f"Medical record & itemized invoice saved for {rec.patient.full_name} (KES {rec.total_amount:,.2f})!")
    else:
        _flash_form_errors(request, form, prefix="Medical Record — ")
    return redirect(f"{reverse('dashboard')}#section-records")


# Edit / Update Existing Medical Record
@login_required(login_url='login')
@require_POST
def edit_medical_record(request, pk):
    record = get_object_or_404(MedicalRecord, pk=pk)
    form = MedicalRecordForm(request.POST, instance=record)
    if form.is_valid():
        rec = form.save(commit=False)
        rec.treatment = rec.treatment_notes
        rec.save()
        messages.success(request, f"Medical record & invoice updated for {rec.patient.full_name} (KES {rec.total_amount:,.2f})!")
    else:
        _flash_form_errors(request, form, prefix="Update Medical Record — ")
    return redirect(f"{reverse('dashboard')}#section-records")


@login_required(login_url='login')
@require_POST
def add_prescription(request):
    form = PrescriptionForm(request.POST)
    if form.is_valid():
        rx = form.save(commit=False)
        rx.instructions = f"{rx.dosage} · {rx.frequency} · {rx.duration}"
        rx.save()
        messages.success(request, f"Prescription ({rx.medication_name}) issued for {rx.patient.full_name}!")
    else:
        _flash_form_errors(request, form, prefix="Prescription — ")
    return redirect(f"{reverse('dashboard')}#section-prescriptions")


@login_required(login_url='login')
@require_POST
def add_bill(request):
    form = BillForm(request.POST)
    if form.is_valid():
        bill = form.save()
        messages.success(request, f"Invoice created for {bill.patient.full_name} (KES {bill.amount:,.2f})!")
    else:
        _flash_form_errors(request, form, prefix="Invoice — ")
    return redirect(f"{reverse('dashboard')}#section-billing")


@login_required(login_url='login')
@require_POST
def toggle_bill_status(request, pk):
    bill = get_object_or_404(Bill, pk=pk)
    bill.status = 'Paid' if bill.status == 'Pending' else 'Pending'
    bill.save()
    action_text = "marked as Paid" if bill.status == 'Paid' else "reopened as Pending"
    messages.success(request, f"Invoice for {bill.patient.full_name} {action_text}.")
    return redirect(f"{reverse('dashboard')}#section-billing")


# M-Pesa STK Push Simulation / Trigger
@login_required(login_url='login')
@require_POST
def trigger_mpesa_payment(request):
    phone = request.POST.get('phone_number', '').strip()
    amount = request.POST.get('amount', '0')
    patient_name = request.POST.get('patient_name', 'Patient')
    # This prepares your Daraja STK Push endpoint. For now, it provides a feedback alert!
    messages.success(request, f"STK Push Sent to {phone}! Prompting customer for KES {amount} to settle {patient_name}'s bill.")
    return redirect(f"{reverse('dashboard')}#section-billing")


@login_required(login_url='login')
@require_POST
def update_settings(request):
    user_profile = _get_or_create_profile(request.user)
    user_profile.email_alerts = 'email_alerts' in request.POST
    user_profile.sms_reminders = 'sms_reminders' in request.POST
    user_profile.compact_table = 'compact_table' in request.POST
    user_profile.save()
    messages.success(request, "Workspace & notification preferences saved!")
    return redirect(f"{reverse('dashboard')}#section-settings")


@login_required(login_url='login')
def patient_detail(request, pk):
    return redirect('dashboard')

@login_required(login_url='login')
def appointments(request):
    return redirect(f"{reverse('dashboard')}#section-appointments")

@login_required(login_url='login')
def medical_records(request):
    return redirect(f"{reverse('dashboard')}#section-records")

@login_required(login_url='login')
def prescriptions(request):
    return redirect(f"{reverse('dashboard')}#section-prescriptions")

@login_required(login_url='login')
def billing(request):
    return redirect(f"{reverse('dashboard')}#section-billing")

@login_required(login_url='login')
def settings(request):
    return redirect(f"{reverse('dashboard')}#section-settings")