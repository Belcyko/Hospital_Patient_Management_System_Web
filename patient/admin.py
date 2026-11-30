from django.contrib import admin

from patient.models import Patient, Appointment, Bill, MedicalRecord, Notification, Prescription, UserProfile

# Register your models here.
admin.site.register([Patient, Appointment, Bill, MedicalRecord, Notification, Prescription, UserProfile])