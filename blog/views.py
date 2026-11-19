from django.shortcuts import render

from blog.models import Post


def AddPost(request):
    if request.method == "POST":
        print(request.POST)
        title = request.POST.get("title")
        content = request.POST.get("content")
        Post.objects.create(title=title, content=content, author=request.user)
        print('salam')
    return render(request,"addpost.html")