from django.shortcuts import render
from .models import post, Post


def blog_list(request):
    posts = Post.objects.all().order_by('-created_at')

    return render(request,'weblog.html',{'posts':posts})