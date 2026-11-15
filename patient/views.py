from django.shortcuts import render
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login


# Create your views here.
def index(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'index.html', {'form': form})

def login(request):
    return render(request, 'login.html')
def dashboard(request):
    return render(request, 'dashboard.html')
def bookappointment(request):
    return render(request, 'bookappointment.html')
def profile(request):
    return render(request, 'profile.html')