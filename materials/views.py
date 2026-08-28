from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse
from django.urls import reverse
from .forms import MaterialForm
from .models import Material
from .utils import generate_material_number
from django.core.exceptions import ValidationError


def create_material(request):
	"""Handle GET (show empty form) and POST (save draft or submit) for creating materials.

	GET /materials/create/ -> display empty form
	POST /materials/create/ -> validate, generate material_number, save as DRAFT or SUBMITTED
	Supports HTMX: if request is an HTMX request, return the form partial to replace the form area.
	"""
	if request.method == 'POST':
		form = MaterialForm(request.POST)
		is_htmx = request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true'
		action = request.POST.get('action', 'draft')
		if form.is_valid():
			material = form.save(commit=False)
			# generate system material number
			material.material_number = generate_material_number(material.material_type)

			if action == 'submit':
				try:
					material.validate_for_submit()
				except ValidationError as e:
					form.is_bound = True
					if not hasattr(form, 'cleaned_data') or form.cleaned_data is None:
						form.cleaned_data = {}
					for field, errors in e.message_dict.items():
						if isinstance(errors, list):
							for error in errors:
								form.add_error(field, error)
						else:
							form.add_error(field, errors)
					messages.error(request, 'Please fix validation errors before submitting')
					if is_htmx:
						return render(request, 'materials/partials/material_form.html', {'form': form})
					return render(request, 'materials/create_material.html', {'form': form})

				material.status = 'SUBMITTED'
				material.save()
				messages.success(request, f'{material.material_number} submitted')
			else:
				material.status = 'DRAFT'
				material.save()
				messages.success(request, f'Draft saved: {material.material_number}')

			workspace_url = reverse('materials:workspace')
			if is_htmx:
				response = HttpResponse(status=200)
				response['HX-Redirect'] = workspace_url
				return response
			return redirect(workspace_url)
		else:
			# Form invalid; if HTMX return partial with errors
			messages.error(request, 'Please fix form validation errors')
			if is_htmx:
				return render(request, 'materials/partials/material_form.html', {'form': form})
			# For regular POST with form errors, re-render create page
			return render(request, 'materials/create_material.html', {'form': form})
	else:
		form = MaterialForm()

	return render(request, 'materials/create_material.html', {'form': form})


from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q


def material_workspace(request):
	"""Material workspace with search, filters, and pagination.

	Supports HTMX: when the request is HTMX, only the table partial is returned
	so the page can update dynamically without a full reload.
	"""
	qs = Material.objects.all()

	# Filtering
	q = request.GET.get('q', '').strip()
	status = request.GET.get('status', '')
	mtype = request.GET.get('material_type', '')

	if q:
		qs = qs.filter(
			Q(material_number__icontains=q) |
			Q(description__icontains=q) |
			Q(company_id__icontains=q)
		)

	if status:
		qs = qs.filter(status=status)

	if mtype:
		qs = qs.filter(material_type=mtype)

	qs = qs.order_by('-updated_at')

	# Pagination
	page = request.GET.get('page', 1)
	paginator = Paginator(qs, 10)
	try:
		page_obj = paginator.page(page)
	except PageNotAnInteger:
		page_obj = paginator.page(1)
	except EmptyPage:
		page_obj = paginator.page(paginator.num_pages)

	context = {
		'materials': page_obj.object_list,
		'page_obj': page_obj,
		'paginator': paginator,
		'q': q,
		'status': status,
		'material_type': mtype,
	}

	if request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true':
		return render(request, 'materials/partials/material_table.html', context)

	return render(request, 'materials/material_workspace.html', context)


def material_detail(request, pk):
	material = get_object_or_404(Material, pk=pk)
	return render(request, 'materials/material_detail.html', {'material': material})


def edit_material(request, pk):
	material = get_object_or_404(Material, pk=pk)
	if material.status != 'DRAFT':
		messages.warning(request, 'Only draft materials can be edited')
		return redirect('materials:detail', pk=material.pk)

	if request.method == 'POST':
		form = MaterialForm(request.POST, instance=material)
		if form.is_valid():
			form.save()
			messages.success(request, 'Draft updated')
			# HTMX: return updated partial so frontend can refresh without full reload
			if request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true':
				form = MaterialForm(instance=material)
				return render(request, 'materials/partials/material_form.html', {'form': form, 'material': material})
			return redirect('materials:workspace')
	else:
		form = MaterialForm(instance=material)
	return render(request, 'materials/create_material.html', {'form': form, 'material': material})


<<<<<<< Updated upstream
def save_draft(request, pk):
	# placeholder for explicit save-draft endpoint if needed
	return redirect('materials:edit', pk=pk)
=======
def save_draft(request: HttpRequest) -> HttpResponse:
    active_step = int(request.POST.get("active_step", "0"))
    persist_current_draft(request, status="draft")
    context = build_page_context(request, active_step=active_step)
    context["flash_message"] = "Draft saved to SQLite database."
    return render(request, "materials/partials/_wizard_shell.html", context)
>>>>>>> Stashed changes


def submit_material(request, pk):
	material = get_object_or_404(Material, pk=pk)
	if request.method != 'POST':
		return redirect('materials:edit', pk=pk)

	if material.status != 'DRAFT':
		messages.warning(request, 'Only drafts can be submitted')
		if request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true':
			form = MaterialForm(instance=material)
			return render(request, 'materials/partials/material_form.html', {'form': form, 'material': material})
		return redirect('materials:detail', pk=material.pk)

	form = MaterialForm(request.POST or None, instance=material)
	if request.POST:
		if form.is_valid():
			material = form.save(commit=False)
		else:
			messages.error(request, 'Please fix form validation errors before submitting')
			if request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true':
				return render(request, 'materials/partials/material_form.html', {'form': form, 'material': material})
			return render(request, 'materials/create_material.html', {'form': form, 'material': material})

	# Validate material required fields before submission
	try:
		material.validate_for_submit()
	except ValidationError as e:
		form.is_bound = True
		if not hasattr(form, 'cleaned_data') or form.cleaned_data is None:
			form.cleaned_data = {}
		for field, errors in e.message_dict.items():
			if isinstance(errors, list):
				for error in errors:
					form.add_error(field, error)
			else:
				form.add_error(field, errors)
		messages.error(request, 'Please fix validation errors before submitting')
		material.status = 'DRAFT'
		material.save()
		if request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true':
			return render(request, 'materials/partials/material_form.html', {'form': form, 'material': material})
		return render(request, 'materials/create_material.html', {'form': form, 'material': material})

	# All good: change status
	material.status = 'SUBMITTED'
	material.save()
	messages.success(request, f'{material.material_number} submitted')

	workspace_url = reverse('materials:workspace')
	is_htmx = request.headers.get('Hx-Request') == 'true' or request.META.get('HTTP_HX_REQUEST') == 'true'
	if is_htmx:
		response = HttpResponse(status=200)
		response['HX-Redirect'] = workspace_url
		return response

	return redirect(workspace_url)
