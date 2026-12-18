from django.shortcuts import render

# Create your views here.

def AboutUs_page(request):
    return render(request, 'AboutUs.html')