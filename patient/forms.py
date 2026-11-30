import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Patient, Appointment, MedicalRecord, Prescription, Bill, UserProfile


# User Registration Form
class CustomUserRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Grace'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mwangi'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'e.g. grace.mwangi@medicare.co.ke'}))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'e.g. dr.mwangi'})
        if 'password1' in self.fields:
            self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Min 8 chars, 1 uppercase, 1 lowercase, 1 number'})
        if 'password2' in self.fields:
            self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Re-enter your password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_password1(self):
        password = self.cleaned_data.get('password1', '')
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long.")
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter (A-Z).")
        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter (a-z).")
        if not re.search(r'[0-9]', password):
            raise ValidationError("Password must contain at least one number (0-9).")
        return password


# User Login Form
class UserLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your username', 'autofocus': True}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter your password'}))


# Patient Form
class PatientForm(forms.ModelForm):
    patient_id = forms.CharField(label='Patient ID', required=False, disabled=True, widget=forms.TextInput(attrs={'class': 'form-control bg-light'}))

    class Meta:
        model = Patient
        fields = ['status', 'first_name', 'last_name', 'id_number', 'email', 'phone_number', 'date_of_birth', 'age', 'gender', 'blood_group', 'address']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Amani', 'required': True}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Ochieng'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control', 'maxlength': '8', 'minlength': '7', 'inputmode': 'numeric', 'pattern': '[0-9]{7,8}', 'placeholder': '7 or 8 digits', 'required': True}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'patient@email.com', 'required': True}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+254 7XX XXX XXX', 'required': True}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'age': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '130', 'required': True}),
            'gender': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'blood_group': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Residential Address', 'required': True}),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob and dob > timezone.localdate():
            raise ValidationError("Date of Birth cannot be in the future.")
        return dob

    def clean_id_number(self):
        id_num = self.cleaned_data.get('id_number', '').strip()
        if not re.match(r'^[0-9]{7,8}$', id_num):
            raise ValidationError("National ID Number must contain strictly 7 or 8 digits.")
        return id_num

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is not None and (age < 0 or age > 130):
            raise ValidationError("Please enter a valid realistic age between 0 and 130.")
        return age


# Appointment Form
class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['patient', 'doctor_name', 'appointment_date', 'reason', 'status']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'doctor_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Dr. Grace Mwangi', 'required': True}),
            'appointment_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local', 'required': True}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Consultation reason...'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


# Medical Record Form (With Detailed Itemized Fees & Tests)
class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = [
            'patient', 'visit_date', 'diagnosis', 'doctor_name',
            'symptoms', 'lab_tests', 'treatment_notes',
            'consultation_fee', 'lab_fee', 'procedure_fee', 'medication_fee'
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'visit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'diagnosis': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Type 2 Diabetes & Hypertension Review', 'required': True}),
            'doctor_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Attending Physician', 'required': True}),
            'symptoms': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Fatigue, elevated BP (145/95), persistent headaches'}),
            'lab_tests': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. HbA1c, Fasting Blood Sugar, Kidney Function Test, ECG Panel'}),
            'treatment_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Prescribed Metformin 500mg, lifestyle modifications, low sodium diet'}),
            'consultation_fee': forms.NumberInput(attrs={'class': 'form-control fee-input', 'step': '0.01', 'min': '0'}),
            'lab_fee': forms.NumberInput(attrs={'class': 'form-control fee-input', 'step': '0.01', 'min': '0'}),
            'procedure_fee': forms.NumberInput(attrs={'class': 'form-control fee-input', 'step': '0.01', 'min': '0'}),
            'medication_fee': forms.NumberInput(attrs={'class': 'form-control fee-input', 'step': '0.01', 'min': '0'}),
        }

    def clean_visit_date(self):
        visit_date = self.cleaned_data.get('visit_date')
        if visit_date and visit_date > timezone.localdate():
            raise ValidationError("Visit Date cannot be in the future.")
        return visit_date


# Prescription Form
class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['patient', 'medication_name', 'dosage', 'frequency', 'duration', 'prescribed_by']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'medication_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Amoxicillin', 'required': True}),
            'dosage': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 500mg', 'required': True}),
            'frequency': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Twice daily', 'required': True}),
            'duration': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 7 days', 'required': True}),
            'prescribed_by': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Dr. Grace Mwangi', 'required': True}),
        }


# Bill Form
class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['patient', 'description', 'amount', 'due_date']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Outpatient Consultation & Lab Panel', 'required': True}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '1', 'placeholder': 'e.g. 3200.00', 'required': True}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is not None and amount <= 0:
            raise ValidationError("Invoice amount must be greater than KES 0.")
        return amount