import json
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render,redirect,get_object_or_404 as get
from django.views.decorators.http import require_POST
from jsonschema import ValidationError
from . import protocol
from .models import Family,Book,Page,Note,Report
from .forms import Signup,Recipe,Reply,initial,warm_print
from .templatetags.words import say as t

def me(r):
    return getattr(r.user,'family',None)

def visible(r):
    return Book.objects.filter(Q(public=True,hidden=False)|Q(family=me(r)))

def pages(r,b):
    qs = b.pages.defer('original','photo')
    return qs if b.family==me(r) else qs.filter(approved=True)

def read(r,pk,v=None):
    b = get(visible(r),pk=pk)
    qs = pages(r,b)
    p = get(qs,number=v) if v else qs.last()
    if not p:
        raise Http404
    return p

def signup(r):
    if r.user.is_authenticated:
        return redirect('/')
    form = Signup(r.POST if r.method=='POST' else None)
    if r.method=='POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            Family.objects.create(manager=user,name=form.cleaned_data['family'])
        login(r,user)
        return redirect('mine')
    return render(r,'form.html',{'form':form,'heading':t('为家人建一本相册','Start a family album')})

@login_required
def mine(r):
    return redirect(me(r) or '/')

def shelf(r,pk=None):
    family = get(Family,pk=pk) if pk else None
    books = visible(r).filter(family=family) if family else Book.objects.filter(public=True,hidden=False)
    if family and family!=me(r) and not books.exists():
        raise Http404
    reports = Note.objects.filter(page__book__in=books.filter(public=True,hidden=False),page__approved=True,
        hidden=False,kind='success').exclude(family=family)
    cooks = set()
    cards = []
    stars = 0
    for b in books.select_related('family').order_by('-id')[:100]:
        page = pages(r,b).last() if family else b.pages.filter(approved=True).defer('original','photo').last()
        if page:
            cooks.add(page.doc['cook'])
            stars += b.stars.count()
            if not family or not r.GET.get('cook') or page.doc['cook']==r.GET['cook']:
                cards.append(page)
    return render(r,'shelf.html',dict(album=family,owner=family and family==me(r),cards=cards,featured=next((p for p in cards if p.photo),None) if not family else None,
        cooks=sorted(cooks),stars=stars,success=reports.count(),places=reports.exclude(country='').values_list('country',flat=True).distinct()))

def letters(page):
    return page.notes.filter(hidden=False).select_related('family').defer('photo').order_by('-id')

def detail(r,pk,v=None,reply=None):
    p = read(r,pk,v)
    b = p.book
    owner = b.family==me(r)
    public = b.public and p.approved and not b.hidden
    reply = reply or Reply()
    if owner:
        reply.fields['kind'].choices = reply.fields['kind'].choices[2:]
    return render(r,'book.html',dict(p=p,b=b,d=p.doc,owner=owner,public=public,
        versions=pages(r,b).order_by('-number'),reply=reply,
        current=p==pages(r,b).last(),notes=letters(p) if public else [],
        starred=b.stars.filter(pk=me(r).pk).exists() if me(r) else False,
        proposals=Book.objects.filter(parent__book=b,public=True,hidden=False,proposed=True) if owner else []))

@login_required
def edit(r,pk=None,fork=None,proposal=None):
    family = me(r)
    if not family:
        raise Http404
    b = get(Book,family=family,pk=pk) if pk else None
    prev = b.latest if b else None
    parent = get(Page,pk=fork,approved=True,book__public=True,book__hidden=False) if fork else None
    branch = get(Book,pk=proposal,parent__book=b,public=True,hidden=False,proposed=True) if proposal and b else None
    source = branch.pages.filter(approved=True).last() if branch else parent or prev
    data = initial(source.doc) if source else {'language':r.LANGUAGE_CODE}
    if parent:
        data.update(cook='',story='',pride='')
    if branch:
        data.update(cook=prev.doc['cook'],story=prev.doc['story'],pride=prev.doc.get('pride',''))
    data.update(base=prev.number if prev else 0,warm=prev.warm if prev else True)
    form = Recipe(initial=data)
    if r.method=='POST' and 'import' in r.POST:
        try:
            obj = protocol.parse(r.POST['raw'],interview=True)
            obj['recipe'].pop('pride',None)
            form = Recipe(initial={**data,**initial(obj['recipe'])})
            messages.info(r,t('仅载入配方正文，请核对原始出处与授权。','Only recipe text loaded. Check sources and permission.'))
        except (ValueError,KeyError,ValidationError,RecursionError):
            messages.error(r,t('无法读取，请检查 mama/1 格式。','Invalid mama/1 document.'))
    elif r.method=='POST':
        form = Recipe(r.POST,r.FILES)
        if form.is_valid():
            d = form.cleaned_data
            with transaction.atomic():
                if not b:
                    b = Book.objects.create(family=family,parent=parent)
                if d['base'] != b.pages.count():
                    return HttpResponse(t('已有新版本，请返回核对','Version changed. Review latest first.'),status=409)
                photo,original = d['image'] or ((prev.photo,prev.original) if prev and not d['remove'] else (b'',b''))
                credits = list(prev.credits) if prev else []
                if parent or branch:
                    for entry in [credit(r,source), *source.credits]:
                        if entry not in credits:
                            credits.append(entry)
                page = Page.objects.create(credits=credits,book=b,number=d['base']+1,doc=form.document(),photo=photo,original=original,warm=d['warm'],merged=source if branch else None)
                if branch:
                    branch.proposed=False
                    branch.save(update_fields=['proposed'])
            return redirect(page)
    return render(r,'edit.html',dict(form=form,b=b,source=source,branch=branch,parent=parent))

@require_POST
@login_required
def action(r,pk,v):
    p = read(r,pk,v)
    b,f = p.book,me(r)
    if not f:
        raise Http404
    a = r.POST.get('action')
    if b.family==f:
        if a=='withdraw':
            b.public=False
            b.proposed=False
            b.save(update_fields=['public','proposed'])
            return redirect(b)
        if a=='publish' and not b.hidden and b.latest==p:
            if not (r.POST.get('consent') and (not p.photo or r.POST.get('photo_ok')) and
                    all(p.doc.get(k) for k in ('pride','ingredients','steps','cues','conditions'))):
                messages.error(r,t('请补齐食材、步骤、判断和条件（不清楚写未知），并核对授权。','Include ingredients, steps, cues and conditions (unknown is OK), and confirm permissions.'))
                return redirect(p)
            with transaction.atomic():
                p.approved=True
                p.save(update_fields=['approved'])
                b.public=True
                b.save(update_fields=['public'])
            return redirect(p)
    if not b.public or not p.approved or b.hidden:
        raise Http404
    if a=='star' and b.family!=f:
        b.stars.add(f)
    elif a=='unstar':
        b.stars.remove(f)
    elif a=='propose' and b.family==f and b.parent_id:
        b.proposed=True
        b.save(update_fields=['proposed'])
    elif a=='note':
        form = Reply(r.POST,r.FILES)
        if not form.is_valid():
            return detail(r,pk,v,form)
        d = form.cleaned_data
        if d['kind'] in ('success','attempt') and f==b.family:
            return HttpResponse('Independent households only',status=400)
        Note.objects.create(page=p,family=f,photo=(d['image'] or (b'',))[0],
            **{k:d[k] for k in ('kind','changes','result','country','region','city')})
    elif a=='remove':
        get(Note,page=p,family=f,pk=r.POST.get('id')).delete()
    else:
        raise Http404
    return redirect(p)

@require_POST
def report(r,pk):
    b = get(Book,pk=pk,public=True,hidden=False)
    if r.POST.get('reason','').strip():
        Report.objects.create(book=b,reason=r.POST['reason'][:2000])
        messages.info(r,t('已收到，交给维护者核查。','Received for review.'))
    return redirect(b)

def picture(r,pk,v,n=None,original=False):
    p = read(r,pk,v)
    if original:
        if p.book.family!=me(r) or not p.original:
            raise Http404
        return HttpResponse(bytes(p.original),content_type='application/octet-stream',headers={'Content-Disposition':'attachment; filename="original-image"'})
    if n:
        if not (p.approved and p.book.public and not p.book.hidden):
            raise Http404
        data = get(letters(p),pk=n).photo
    else:
        data = p.photo
        if data and p.warm:
            data = warm_print(data)
    if not data:
        raise Http404
    return HttpResponse(bytes(data),content_type='image/jpeg')

def credit(r,p):
    return dict(family=p.book.family.name,cook=p.doc['cook'],version=p.number,url=r.build_absolute_uri(p.get_absolute_url()))

def export(r,pk,v):
    p = read(r,pk,v)
    public = p.approved and p.book.public and not p.book.hidden
    data = dict(format='mama/1',recipe=p.doc,version=p.number,source=credit(r,p),translations=[],
        license='family-share/1' if p.approved else 'private',credits=p.credits,
        responses=[dict(family=n.family.name,**{k:getattr(n,k) for k in ('kind','changes','result','country','region','city')}) for n in letters(p)] if public else [])
    return JsonResponse(data,json_dumps_params={'ensure_ascii':False,'indent':2},headers={'Content-Disposition':f'attachment; filename="mama-{pk}-v{v}.json"'})
