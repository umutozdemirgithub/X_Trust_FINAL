"""Minimal dependency-free OOXML workbook; strings are never formulas."""
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree.ElementTree import Element, SubElement, tostring
import math

NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'

def write_xlsx(path, sheets):
    def xml(node): return tostring(node, encoding='utf-8', xml_declaration=True)
    types=Element('Types',xmlns=CT)
    for ext,typ in [('rels','application/vnd.openxmlformats-package.relationships+xml'),('xml','application/xml')]:
        SubElement(types,'Default',Extension=ext,ContentType=typ)
    SubElement(types,'Override',PartName='/xl/workbook.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml')
    root=Element('Relationships',xmlns=PKG)
    SubElement(root,'Relationship',Id='rId1',Type=REL+'/officeDocument',Target='xl/workbook.xml')
    book=Element('workbook',{'xmlns':NS,'xmlns:r':REL}); names=SubElement(book,'sheets')
    rels=Element('Relationships',xmlns=PKG)
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for i,(name,rows) in enumerate(sheets.items(),1):
            target=f'worksheets/sheet{i}.xml'
            SubElement(names,'sheet',{'name':name,'sheetId':str(i),'r:id':f'rId{i}'})
            SubElement(rels,'Relationship',Id=f'rId{i}',Type=REL+'/worksheet',Target=target)
            SubElement(types,'Override',PartName='/xl/'+target,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
            sheet=Element('worksheet',xmlns=NS); data=SubElement(sheet,'sheetData')
            for j,values in enumerate(rows,1):
                row=SubElement(data,'row',r=str(j))
                for value in values:
                    cell=SubElement(row,'c')
                    if value is None: continue
                    if isinstance(value,(int,float)) and math.isfinite(value): SubElement(cell,'v').text=str(value)
                    else:
                        cell.set('t','inlineStr'); SubElement(SubElement(cell,'is'),'t').text=str(value)
            z.writestr('xl/'+target,xml(sheet))
        for name,node in [('[Content_Types].xml',types),('_rels/.rels',root),('xl/workbook.xml',book),('xl/_rels/workbook.xml.rels',rels)]: z.writestr(name,xml(node))
