from django.contrib import admin
from django.urls import path
from patient import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.login, name='root'),
    path('index/', views.index, name='index'),
    path('login/', views.login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Patient Actions
    path('add-patient/', views.add_patient, name='add_patient'),
    path('patients/<int:pk>/', views.patient_detail, name='patient_detail'),
    path('patients/<int:pk>/edit/', views.patient_edit, name='patient_edit'),
    path('patients/<int:pk>/delete/', views.patient_delete, name='patient_delete'),

    # Profile
    path('profile/', views.profile, name='profile'),

    # Appointments
    path('appointments/', views.appointments, name='appointments'),
    path('bookappointment/', views.bookappointment, name='bookappointment'),
    path('appointments/<int:pk>/status/', views.update_appointment_status, name='update_appointment_status'),

    # Medical Records (Add & Update)
    path('medical-records/', views.medical_records, name='medical_records'),
    path('medical-records/add/', views.add_medical_record, name='add_medical_record'),
    path('medical-records/<int:pk>/edit/', views.edit_medical_record, name='edit_medical_record'),

    # Prescriptions
    path('prescriptions/', views.prescriptions, name='prescriptions'),
    path('prescriptions/add/', views.add_prescription, name='add_prescription'),

    # Billing & Invoices
    path('billing/', views.billing, name='billing'),
    path('billing/add/', views.add_bill, name='add_bill'),
    path('billing/<int:pk>/toggle-status/', views.toggle_bill_status, name='toggle_bill_status'),
    path('billing/mpesa-prompt/', views.trigger_mpesa_payment, name='trigger_mpesa_payment'),

    # Settings
    path('settings/', views.settings, name='settings'),
    path('settings/update/', views.update_settings, name='update_settings'),
]