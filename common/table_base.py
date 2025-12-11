from django_tables2 import SingleTableView, RequestConfig
from django_tables2.export.views import ExportMixin


class FilteredSingleTableView(ExportMixin, SingleTableView):
    """
    Class-based view for all tables that support filtering.
    Inherits from ExportMixin which allows for immediate table download by appending _export to the URL.
    This class does not accommodate creating a workbook with multiple sheets
    See internal version of the Django application if this is required.
    """
    filter_class = None
    form_helper_class = None
    paginate_by = None

    def get_queryset(self):
        qs = super(FilteredSingleTableView, self).get_queryset()
        self.filter = self.filter_class(self.request.GET, queryset=qs)
        self.filter.form.helper = self.form_helper_class()
        return self.filter.qs

    def get_table(self):
        table = super(FilteredSingleTableView, self).get_table()
        RequestConfig(self.request, paginate={'per_page': self.paginate_by}).configure(table)
        return table

    def get_context_data(self, **kwargs):
        context = super(FilteredSingleTableView, self).get_context_data(**kwargs)
        context['filter'] = self.filter
        return context
