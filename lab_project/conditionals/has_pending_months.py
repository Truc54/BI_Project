if 'condition' not in globals():
    from mage_ai.data_preparation.decorators import condition


@condition
def has_pending_months(window_data, *args, **kwargs):
    """Khi hết tháng, bỏ qua loader và toàn bộ nhánh ghi dữ liệu."""
    return bool(window_data['target_months'])
