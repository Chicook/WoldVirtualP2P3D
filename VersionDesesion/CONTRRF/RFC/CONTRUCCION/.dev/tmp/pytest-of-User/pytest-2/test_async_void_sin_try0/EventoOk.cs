async void OnClick(object s, EventArgs e) { try { Hacer(); } catch { /* intencional: no reentrar */ } }
