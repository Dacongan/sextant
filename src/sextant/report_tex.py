"""Las órdenes de LaTeX de sextant.tex: \\sx, \\sxhoja, \\sxtabla, \\sxgrafica y \\sxcarpeta.

Están escritas en expl3, el lenguaje de programación de LaTeX, que ya viene en él. Cada pieza de una
hoja se guarda en una orden de nombre «sextant/hoja/nombre/trozo», que \\SextantSet define.
"""

from sextant.i18n import tr


MANUAL = tr("https://dacongan.github.io/sextant/informe/")


def message(text: str) -> str:
    """Un mensaje de error de Sextant, para escribirlo dentro de \\PackageError."""
    return text.replace("\\", "\\string\\")


def macros() -> str:
    """Las órdenes, con sus mensajes de error en el idioma elegido."""
    messages = {
        "NoSheet": tr("No sé de qué hoja es «{}». Pon antes {}, o la hoja delante: {}",
                      "#2", tr("\\sxhoja") + "{motor}", "\\sx{motor/#2}"),
        "NotASheet": tr("No hay ninguna hoja «{}» en sextant.tex. Mira el nombre del archivo y vuelve a exportar", "#1"),
        "Twice": tr("La hoja «{}» está dos veces: sextant.tex se incluye dos veces, u otra carpeta tiene una hoja que se llama igual", "#1"),
        "Missing": tr("La hoja «{}» no tiene «{}». Mira cómo se llama en la hoja y vuelve a exportar", "#1", "#2"),
        "Why": tr("«{}», de la hoja «{}», {}", "#2", "#1", "#3"),
        "NoU": tr("«{}», de la hoja «{}», no tiene incertidumbre", "#2", "#1"),
        "NoUnit": tr("«{}», de la hoja «{}», no tiene unidad", "#2", "#1"),
        "NoEquation": tr("«{}», de la hoja «{}», no es un ajuste, y no tiene ecuación", "#2", "#1"),
        "NoTable": tr("«{}», de la hoja «{}», no es una tabla", "#2", "#1"),
        "NoPlot": tr("«{}», de la hoja «{}», no es una gráfica", "#2", "#1"),
        "NoFile": tr("No se encuentra la gráfica {}. Di una vez en qué carpeta está, desde tu documento principal: {}",
                     "#3", tr("\\sxcarpeta") + "{" + tr("hojas") + "}"),
        "Digits": tr("«{}», de la hoja «{}», no se puede escribir con esas cifras: valen 1 o 2 si lleva ±, y de 1 a 6 si no",
                     "#2", "#1"),
        "Option": tr("No existe la opción «{}». Valen {}", "#1", tr("valor, u, unidad, cifras=2, ecuacion")),
    }
    lines = [f"\\def\\SextantMsg{name}#1#2#3{{{message(text)}}}" for name, text in messages.items()]
    lines.append(f"\\def\\SextantHelp{{{MANUAL}}}")
    return "\n".join(lines) + "\n" + CODE


CODE = r"""\ExplSyntaxOn
\clist_map_inline:nn { amsmath, booktabs, graphicx, siunitx }
  { \cs_if_exist:cF { ver@#1.sty } { \RequirePackage {#1} } }
\cs_if_exist:NF \SextantCurrent
  {
    \str_new:N \SextantCurrent
    \str_new:N \g_sextant_folder_str
    \str_new:N \g_sextant_file_sheet_str
    \str_new:N \l_sextant_sheet_str
    \str_new:N \l_sextant_name_str
    \str_new:N \l_sextant_what_str
    \str_new:N \l_sextant_path_str
    \str_new:N \l_sextant_file_str
    \tl_new:N \l_sextant_mark_tl
    \tl_new:N \l_sextant_digits_tl
    \seq_new:N \l_sextant_parts_seq
    \bool_new:N \l_sextant_found_bool
    \tl_if_exist:NT \l_text_case_exclude_arg_tl
      { \tl_put_right:Nn \l_text_case_exclude_arg_tl { \SextantShow } }
    \AtBeginDocument
      {
        \cs_if_exist:NT \pdfstringdefDisableCommands
          { \pdfstringdefDisableCommands { \cs_set_eq:NN \SextantShow \SextantBookmark } }
      }
  }
\cs_generate_variant:Nn \tl_replace_all:Nnn { Nen }
\cs_generate_variant:Nn \seq_set_split:Nnn { NnV }
\exp_args_generate:n { vv }

"""

# Lo que escribe cada hoja: su nombre y sus piezas.
CODE += r"""\cs_set_protected:Npn \SextantSheet #1
  {
    \str_gset:Nn \g_sextant_file_sheet_str {#1}
    \cs_if_exist:cT { sextant/ \tl_to_str:n {#1} //folder }
      { \PackageError { sextant } { \SextantMsgTwice { \tl_to_str:n {#1} } { } { } } { \SextantHelp } }
    \str_clear:N \l_sextant_path_str
    \cs_if_exist:NT \CurrentFilePath
      { \str_set:Ne \l_sextant_path_str { \CurrentFilePath } }
    \str_if_empty:NF \l_sextant_path_str { \str_put_right:Nn \l_sextant_path_str { / } }
    \cs_gset_eq:cN { sextant/ \tl_to_str:n {#1} //folder } \l_sextant_path_str
  }
\cs_set_protected:Npn \SextantSet #1#2#3
  { \cs_gset:cpn { sextant/ \g_sextant_file_sheet_str / \tl_to_str:n {#1} /#2 } {#3} }

"""

# Buscar una pieza: \sextant_find:nn {hoja} {nombre, u otra hoja/nombre}, y el error si no está.
CODE += r"""\cs_set:Npn \sextant_field:n #1 { sextant/ \l_sextant_sheet_str / \l_sextant_name_str /#1 }
\cs_set_protected:Npn \sextant_if:nTF #1 { \cs_if_exist:cTF { \sextant_field:n {#1} } }
\cs_set_protected:Npn \sextant_fail:Nn #1#2
  {
    \PackageError { sextant } { #1 { \l_sextant_sheet_str } { \l_sextant_name_str } {#2} } { \SextantHelp }
    \cs_set:cpn { UTFviii@undefined@err } ##1 { ? }
    \textbf { ?? \l_sextant_mark_tl ?? }
  }
\cs_set_protected:Npn \sextant_find:nn #1#2
  {
    \bool_set_false:N \l_sextant_found_bool
    \tl_set:Nn \l_sextant_mark_tl {#2}
    \tl_replace_all:Nen \l_sextant_mark_tl { \char_generate:nn { 95 } { 8 } } { \textunderscore }
    \tl_if_eq:nnTF {#1} { \SextantCurrent }
      { \str_set_eq:NN \l_sextant_sheet_str \SextantCurrent }
      { \str_set:Nn \l_sextant_sheet_str {#1} }
    \str_set:Nn \l_sextant_name_str {#2}
    \seq_set_split:NnV \l_sextant_parts_seq { / } \l_sextant_name_str
    \int_compare:nNnT { \seq_count:N \l_sextant_parts_seq } > { 1 }
      { \str_set:Ne \l_sextant_sheet_str { \seq_item:Nn \l_sextant_parts_seq { 1 } } }
    \str_set:Ne \l_sextant_name_str { \seq_item:Nn \l_sextant_parts_seq { -1 } }
    \str_if_empty:NTF \l_sextant_sheet_str
      { \sextant_fail:Nn \SextantMsgNoSheet { } }
      {
        \cs_if_exist:cTF { sextant/ \l_sextant_sheet_str //folder }
          {
            \bool_lazy_or:nnTF
              { \cs_if_exist_p:c { \sextant_field:n { all } } }
              { \cs_if_exist_p:c { \sextant_field:n { why } } }
              { \bool_set_true:N \l_sextant_found_bool }
              { \sextant_fail:Nn \SextantMsgMissing { } }
          }
          { \sextant_fail:Nn \SextantMsgNotASheet { } }
      }
  }

"""

# \sx se expande hasta \SextantShow, con la hoja ya puesta: así vale en títulos, pies e índices.
# Todo va en un solo argumento para que los encabezados en mayúsculas no cambien el nombre.
CODE += r"""\DeclareExpandableDocumentCommand \sx { O{} m }
  { \SextantShow { { \SextantCurrent } {#1} {#2} } }
\cs_set_protected:Npn \SextantShow #1 { \sextant_show:nnn #1 }
\cs_set:Npn \SextantBookmark #1 { \sextant_bookmark:nnn #1 }
\cs_set:Npn \sextant_bookmark:nnn #1#2#3
  {
    \cs_if_exist:cTF { sextant/#1/ \tl_to_str:n {#3} /text }
      { \use:c { sextant/#1/ \tl_to_str:n {#3} /text } }
      {
        \cs_if_exist:cTF { sextant/ \tl_to_str:n {#3} /text }
          { \use:c { sextant/ \tl_to_str:n {#3} /text } }
          { \tl_to_str:n {#3} }
      }
  }
\keys_define:nn { sextant }
  {
    valor .code:n = \str_set:Nn \l_sextant_what_str { value } ,
    value .code:n = \str_set:Nn \l_sextant_what_str { value } ,
    u .code:n = \str_set:Nn \l_sextant_what_str { u } ,
    unidad .code:n = \str_set:Nn \l_sextant_what_str { unit } ,
    unit .code:n = \str_set:Nn \l_sextant_what_str { unit } ,
    ecuacion .code:n = \str_set:Nn \l_sextant_what_str { equation } ,
    """ + tr("ecuación") + r""" .code:n = \str_set:Nn \l_sextant_what_str { equation } ,
    equation .code:n = \str_set:Nn \l_sextant_what_str { equation } ,
    cifras .tl_set:N = \l_sextant_digits_tl ,
    digits .tl_set:N = \l_sextant_digits_tl ,
    unknown .code:n = \PackageError { sextant } { \SextantMsgOption { \l_keys_key_str } { } { } } { \SextantHelp } ,
  }
\cs_set_protected:Npn \sextant_show:nnn #1#2#3
  {
    \group_begin:
    \sextant_find:nn {#1} {#3}
    \bool_if:NT \l_sextant_found_bool
      {
        \str_set:Nn \l_sextant_what_str { all }
        \tl_clear:N \l_sextant_digits_tl
        \keys_set:nn { sextant } {#2}
        \str_if_eq:VnTF \l_sextant_what_str { equation }
          {
            \sextant_if:nTF { equation }
              { \ensuremath { \use:c { \sextant_field:n { equation } } } }
              { \sextant_fail:Nn \SextantMsgNoEquation { } }
          }
          {
            \sextant_if:nTF { why }
              { \sextant_fail:Nn \SextantMsgWhy { \use:c { \sextant_field:n { why } } } }
              { \sextant_number: }
          }
      }
    \group_end:
  }
\cs_set_protected:Npn \sextant_number:
  {
    \str_case:VnF \l_sextant_what_str
      {
        { unit }
          {
            \sextant_if:nTF { unit }
              { \exp_args:Nv \unit { \sextant_field:n { unit } } }
              { \sextant_fail:Nn \SextantMsgNoUnit { } }
          }
        { u }
          {
            \sextant_if:nTF { u }
              { \sextant_digits: }
              { \sextant_fail:Nn \SextantMsgNoU { } }
          }
      }
      { \sextant_digits: }
  }
\cs_set_protected:Npn \sextant_digits:
  {
    \sextant_if:nTF { \l_sextant_what_str \l_sextant_digits_tl }
      { \ensuremath { \use:c { \sextant_field:n { \l_sextant_what_str \l_sextant_digits_tl } } } }
      {
        \bool_set_false:N \l_sextant_found_bool
        \sextant_if:nTF { raw }
          {
            \clist_map_inline:nn { 1, 2, 3, 4, 5, 6 }
              { \str_if_eq:VnT \l_sextant_digits_tl {##1} { \bool_set_true:N \l_sextant_found_bool } }
          }
          { }
        \bool_if:NTF \l_sextant_found_bool
          {
            \sisetup { round-mode = figures , round-precision = \l_sextant_digits_tl }
            \bool_lazy_and:nnTF
              { \str_if_eq_p:Vn \l_sextant_what_str { all } }
              { \cs_if_exist_p:c { \sextant_field:n { unit } } }
              { \exp_args:Nvv \qty { \sextant_field:n { raw } } { \sextant_field:n { unit } } }
              { \exp_args:Nv \num { \sextant_field:n { raw } } }
          }
          { \sextant_fail:Nn \SextantMsgDigits { } }
      }
  }

"""

# Tablas y gráficas. Una gráfica se busca en \sxcarpeta, junto a sextant.tex y junto al documento.
CODE += r"""\DeclareDocumentCommand \sxtabla { m }
  {
    \group_begin:
    \sextant_find:nn { \SextantCurrent } {#1}
    \bool_if:NT \l_sextant_found_bool
      {
        \sextant_if:nTF { table }
          { \use:c { \sextant_field:n { table } } }
          { \sextant_fail:Nn \SextantMsgNoTable { } }
      }
    \group_end:
  }
\cs_set_protected:Npn \sextant_try:n #1
  {
    \str_if_empty:NT \l_sextant_path_str
      { \file_if_exist:nT {#1} { \str_set:Ne \l_sextant_path_str {#1} } }
  }
\DeclareDocumentCommand \sxgrafica { O{} m }
  {
    \group_begin:
    \sextant_find:nn { \SextantCurrent } {#2}
    \bool_if:NT \l_sextant_found_bool
      {
        \sextant_if:nTF { plot }
          {
            \str_set:Ne \l_sextant_file_str { \exp_args:Nv \tl_to_str:n { \sextant_field:n { plot } } }
            \str_clear:N \l_sextant_path_str
            \str_if_empty:NF \g_sextant_folder_str
              { \sextant_try:n { \g_sextant_folder_str \l_sextant_file_str } }
            \sextant_try:n { \use:c { sextant/ \l_sextant_sheet_str //folder } \l_sextant_file_str }
            \sextant_try:n { \l_sextant_file_str }
            \str_if_empty:NTF \l_sextant_path_str
              { \sextant_fail:Nn \SextantMsgNoFile { \l_sextant_file_str } }
              { \use:e { \exp_not:n { \includegraphics [#1] } { \l_sextant_path_str } } }
          }
          { \sextant_fail:Nn \SextantMsgNoPlot { } }
      }
    \group_end:
  }

"""

# De qué hoja son los nombres, dónde están las gráficas, y las órdenes en inglés.
CODE += r"""\DeclareDocumentCommand \sxhoja { m }
  {
    \str_gset:Nn \SextantCurrent {#1}
    \cs_if_exist:cF { sextant/ \SextantCurrent //folder }
      { \PackageError { sextant } { \SextantMsgNotASheet { \SextantCurrent } { } { } } { \SextantHelp } }
  }
\DeclareDocumentCommand \sxcarpeta { m }
  {
    \str_gset:Nn \g_sextant_folder_str {#1}
    \str_if_empty:NF \g_sextant_folder_str
      {
        \str_if_eq:eeF { \str_item:Nn \g_sextant_folder_str { -1 } } { / }
          { \str_gput_right:Nn \g_sextant_folder_str { / } }
      }
  }
\cs_set_eq:NN \sxsheet \sxhoja
\cs_set_eq:NN \sxtable \sxtabla
\cs_set_eq:NN \sxplot \sxgrafica
\cs_set_eq:NN \sxfolder \sxcarpeta
\ExplSyntaxOff"""
